-- Job Alert Bot: initial schema.
--
-- Security model
--   * Row Level Security is enabled on every table in the exposed `public` schema.
--   * Only signed-in users (role `authenticated`) can read jobs and the status tables.
--   * Each user can only read and change their own profile and saved/applied jobs.
--   * The collector writes with the database owner role over a direct connection
--     (GitHub Actions secret), never through the public API.
--   * Internal helpers live in `app_private`, which the API does not expose.

create schema if not exists app_private;
revoke all on schema app_private from public, anon, authenticated;

-- ---------------------------------------------------------------------------
-- Validation helpers
-- ---------------------------------------------------------------------------
create or replace function app_private.valid_person_name(value text)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select value is not null
    and value = btrim(value)
    and char_length(value) between 2 and 80
    and value !~ '[0-9<>{}\[\]@#$%^&*_=+|\\/~`"!?;:]'
    and value !~ '[[:cntrl:]]'
    and value !~ '\s{2,}';
$$;

create or replace function app_private.valid_profile_title(value text)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select value is not null
    and value = btrim(value)
    and char_length(value) between 2 and 100
    and value !~ '[<>{}\[\]`\\]'
    and value !~ '[[:cntrl:]]';
$$;

-- ---------------------------------------------------------------------------
-- Jobs (written by the collector, read by signed-in users)
-- ---------------------------------------------------------------------------
create table public.jobs (
  id                 text primary key check (char_length(id) <= 300),
  source             text not null,
  source_key         text not null,
  external_id        text not null,
  title              text not null check (char_length(title) between 1 and 200),
  company            text not null check (char_length(company) between 1 and 120),
  url                text not null check (url ~ '^https://' and char_length(url) <= 2000),
  location           text check (char_length(location) <= 200),
  countries          text[] not null default '{}',
  match_countries    text[] not null default '{}',
  remote_unspecified boolean not null default false,
  remote_label       text check (char_length(remote_label) <= 200),
  work_mode          text not null default 'unknown' check (work_mode in ('remote', 'hybrid', 'onsite', 'unknown')),
  posted_at          timestamptz,
  first_seen_at      timestamptz not null default now(),
  last_seen_at       timestamptz not null default now(),
  listed_at          timestamptz generated always as (coalesce(posted_at, first_seen_at)) stored,
  closed_at          timestamptz,
  expires_at         timestamptz,
  snippet            text check (char_length(snippet) <= 520),
  employment_type    text check (char_length(employment_type) <= 40),
  salary             text check (char_length(salary) <= 80),
  category           text not null,
  seniority          text check (seniority in ('intern', 'junior', 'mid', 'senior', 'lead', 'manager')),
  skills             text[] not null default '{}',
  dedupe_key         text not null,
  source_priority    smallint not null default 0,
  duplicate_of       text,
  search_vector      tsvector generated always as (
                       to_tsvector('simple'::regconfig, coalesce(title, '') || ' ' || coalesce(company, ''))
                     ) stored
);

comment on table public.jobs is 'Aggregated IT jobs. posted_at is NULL when the source gives no date; listed_at then falls back to first_seen_at.';

create index jobs_active_listed_idx on public.jobs (listed_at desc) where closed_at is null and duplicate_of is null;
create index jobs_match_countries_idx on public.jobs using gin (match_countries);
create index jobs_skills_idx on public.jobs using gin (skills);
create index jobs_search_idx on public.jobs using gin (search_vector);
create index jobs_source_key_idx on public.jobs (source_key);
create index jobs_dedupe_key_idx on public.jobs (dedupe_key);

alter table public.jobs enable row level security;
revoke all on public.jobs from public, anon, authenticated;
grant select on public.jobs to authenticated;

create policy "Signed-in users can read jobs"
  on public.jobs for select to authenticated
  using (true);

-- ---------------------------------------------------------------------------
-- Profiles (one per user, created automatically at first sign-in)
-- ---------------------------------------------------------------------------
create table public.profiles (
  id            uuid primary key references auth.users (id) on delete cascade,
  email         text,
  full_name     text check (full_name is null or app_private.valid_person_name(full_name)),
  profile_title text check (profile_title is null or app_private.valid_profile_title(profile_title)),
  phone_e164    text check (phone_e164 is null or phone_e164 ~ '^\+[1-9][0-9]{6,14}$'),
  phone_country text check (phone_country is null or phone_country ~ '^[A-Z]{2}$'),
  avatar_url    text check (avatar_url is null or (avatar_url ~ '^https://' and char_length(avatar_url) <= 500)),
  provider      text,
  onboarded_at  timestamptz,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now(),
  constraint phone_pair check ((phone_e164 is null) = (phone_country is null))
);

alter table public.profiles enable row level security;
revoke all on public.profiles from public, anon, authenticated;
grant select on public.profiles to authenticated;
grant update (full_name, profile_title, phone_e164, phone_country) on public.profiles to authenticated;

create policy "Users can read their own profile"
  on public.profiles for select to authenticated
  using (id = (select auth.uid()));

create policy "Users can update their own profile"
  on public.profiles for update to authenticated
  using (id = (select auth.uid()))
  with check (id = (select auth.uid()));

create or replace function app_private.profiles_before_update()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  if new.full_name is not null and old.onboarded_at is null then
    new.onboarded_at := now();
  end if;
  return new;
end;
$$;

create trigger profiles_before_update
  before update on public.profiles
  for each row execute function app_private.profiles_before_update();

-- Copies the name, email and avatar the provider (Google/GitHub) shares into the profile.
-- Values that fail validation are left empty so sign-in itself can never fail here.
create or replace function app_private.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  candidate text;
  avatar text;
begin
  candidate := left(btrim(regexp_replace(coalesce(
      new.raw_user_meta_data ->> 'full_name',
      new.raw_user_meta_data ->> 'name',
      ''), '\s+', ' ', 'g')), 80);
  if not app_private.valid_person_name(candidate) then
    candidate := null;
  end if;
  avatar := new.raw_user_meta_data ->> 'avatar_url';
  if avatar is null or avatar !~ '^https://' or char_length(avatar) > 500 then
    avatar := null;
  end if;
  insert into public.profiles (id, email, full_name, avatar_url, provider)
  values (new.id, new.email, candidate, avatar, new.raw_app_meta_data ->> 'provider')
  on conflict (id) do nothing;
  return new;
exception when others then
  -- Never block sign-in because of profile data; the user completes the profile form instead.
  insert into public.profiles (id, email) values (new.id, new.email) on conflict (id) do nothing;
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function app_private.handle_new_user();

create or replace function app_private.handle_user_email_change()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  update public.profiles set email = new.email where id = new.id;
  return new;
end;
$$;

create trigger on_auth_user_email_changed
  after update of email on auth.users
  for each row execute function app_private.handle_user_email_change();

-- ---------------------------------------------------------------------------
-- Saved and applied jobs (per user)
-- ---------------------------------------------------------------------------
create table public.user_jobs (
  user_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  job_id     text not null references public.jobs (id) on delete cascade,
  saved      boolean not null default false,
  applied    boolean not null default false,
  saved_at   timestamptz,
  applied_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  primary key (user_id, job_id)
);

create index user_jobs_job_idx on public.user_jobs (job_id);

alter table public.user_jobs enable row level security;
revoke all on public.user_jobs from public, anon, authenticated;
grant select, delete on public.user_jobs to authenticated;
grant insert (job_id, saved, applied) on public.user_jobs to authenticated;
grant update (saved, applied) on public.user_jobs to authenticated;

create policy "Users can read their own saved jobs"
  on public.user_jobs for select to authenticated
  using (user_id = (select auth.uid()));

create policy "Users can add their own saved jobs"
  on public.user_jobs for insert to authenticated
  with check (user_id = (select auth.uid()));

create policy "Users can change their own saved jobs"
  on public.user_jobs for update to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

create policy "Users can remove their own saved jobs"
  on public.user_jobs for delete to authenticated
  using (user_id = (select auth.uid()));

create or replace function app_private.user_jobs_timestamps()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at := now();
  if tg_op = 'INSERT' then
    new.user_id := auth.uid();
  end if;
  new.saved_at := case when new.saved then coalesce(case when tg_op = 'UPDATE' then old.saved_at end, now()) end;
  new.applied_at := case when new.applied then coalesce(case when tg_op = 'UPDATE' then old.applied_at end, now()) end;
  return new;
end;
$$;

create trigger user_jobs_timestamps
  before insert or update on public.user_jobs
  for each row execute function app_private.user_jobs_timestamps();

-- ---------------------------------------------------------------------------
-- Collector runs (public status page for signed-in users)
-- ---------------------------------------------------------------------------
create table public.collector_runs (
  id          uuid primary key,
  started_at  timestamptz not null,
  finished_at timestamptz,
  status      text not null check (status in ('running', 'ok', 'partial', 'failed')),
  totals      jsonb not null default '{}'::jsonb
);

create table public.source_runs (
  id            bigint generated always as identity primary key,
  run_id        uuid not null references public.collector_runs (id) on delete cascade,
  source        text not null,
  source_key    text not null,
  label         text not null,
  status        text not null check (status in ('ok', 'partial', 'failed', 'skipped')),
  fetched       integer not null default 0,
  kept          integer not null default 0,
  dropped       jsonb not null default '{}'::jsonb,
  field_fill    jsonb not null default '{}'::jsonb,
  field_errors  jsonb not null default '{}'::jsonb,
  duration_ms   integer not null default 0,
  error         text check (char_length(error) <= 500),
  created_at    timestamptz not null default now()
);

create index source_runs_key_created_idx on public.source_runs (source_key, created_at desc);
create index source_runs_run_idx on public.source_runs (run_id);

alter table public.collector_runs enable row level security;
alter table public.source_runs enable row level security;
revoke all on public.collector_runs, public.source_runs from public, anon, authenticated;
grant select on public.collector_runs, public.source_runs to authenticated;

create policy "Signed-in users can read collector runs"
  on public.collector_runs for select to authenticated using (true);
create policy "Signed-in users can read source runs"
  on public.source_runs for select to authenticated using (true);

-- ---------------------------------------------------------------------------
-- API functions
-- ---------------------------------------------------------------------------

-- Search with ranking: title match first, then number of matching skills, then newest.
create or replace function public.search_jobs(
  p_query                       text    default null,
  p_skills                      text[]  default null,
  p_countries                   text[]  default null,
  p_include_unspecified_remote  boolean default true,
  p_work_modes                  text[]  default null,
  p_categories                  text[]  default null,
  p_seniorities                 text[]  default null,
  p_days                        integer default 30,
  p_limit                       integer default 30,
  p_offset                      integer default 0
)
returns table (
  id text, title text, company text, url text, location text, countries text[], remote_label text,
  work_mode text, posted_at timestamptz, listed_at timestamptz, date_estimated boolean, snippet text,
  employment_type text, salary text, category text, seniority text, skills text[], source text,
  title_rank real, skill_matches integer, saved boolean, applied boolean, total_count bigint
)
language sql
stable
security invoker
set search_path = ''
as $$
  with params as (
    select
      nullif(btrim(left(p_query, 100)), '') as q,
      case when p_skills is null or cardinality(p_skills) = 0 then null else p_skills[1:20] end as skills,
      case when p_countries is null or cardinality(p_countries) = 0 then null else p_countries end as countries,
      case when p_work_modes is null or cardinality(p_work_modes) = 0 then null else p_work_modes end as modes,
      case when p_categories is null or cardinality(p_categories) = 0 then null else p_categories end as categories,
      case when p_seniorities is null or cardinality(p_seniorities) = 0 then null else p_seniorities end as levels,
      greatest(1, least(coalesce(p_days, 30), 30)) as days,
      greatest(1, least(coalesce(p_limit, 30), 100)) as lim,
      greatest(0, least(coalesce(p_offset, 0), 5000)) as off
  ),
  q as (
    select p.*,
      case when p.q is null then null else websearch_to_tsquery('simple'::regconfig, p.q) end as tsq,
      case when p.q is null then null
           else '%' || replace(replace(replace(p.q, '\', '\\'), '%', '\%'), '_', '\_') || '%' end as pattern
    from params p
  ),
  matched as (
    select j.*,
      (case when q.q is null then 0
            else (case when j.title ilike q.pattern then 2 else 0 end)
               + coalesce(ts_rank(j.search_vector, q.tsq), 0) end)::real as title_rank,
      (case when q.skills is null then 0
            else (select count(*) from unnest(j.skills) s where s = any(q.skills)) end)::integer as skill_matches
    from public.jobs j, q
    where j.closed_at is null
      and j.duplicate_of is null
      and (j.expires_at is null or j.expires_at > now())
      and j.listed_at >= now() - make_interval(days => q.days)
      and (q.q is null or j.title ilike q.pattern or j.search_vector @@ q.tsq)
      and (q.skills is null or j.skills && q.skills)
      and (q.countries is null or j.match_countries && q.countries
           or (p_include_unspecified_remote and j.remote_unspecified))
      and (q.modes is null or j.work_mode = any(q.modes))
      and (q.categories is null or j.category = any(q.categories))
      and (q.levels is null or j.seniority = any(q.levels)
           or ('unspecified' = any(q.levels) and j.seniority is null))
  )
  select m.id, m.title, m.company, m.url, m.location, m.countries, m.remote_label, m.work_mode, m.posted_at,
         m.listed_at, m.posted_at is null, m.snippet, m.employment_type, m.salary, m.category, m.seniority,
         m.skills, m.source, m.title_rank, m.skill_matches,
         coalesce(uj.saved, false), coalesce(uj.applied, false), count(*) over ()
  from matched m
  left join public.user_jobs uj on uj.job_id = m.id and uj.user_id = (select auth.uid())
  order by m.title_rank desc, m.skill_matches desc, m.listed_at desc, m.id
  limit (select lim from params) offset (select off from params);
$$;

-- Counts for the filter panel (active jobs of the last 30 days).
create or replace function public.job_facets()
returns jsonb
language sql
stable
security invoker
set search_path = ''
as $$
  with active as (
    select * from public.jobs
    where closed_at is null and duplicate_of is null and listed_at >= now() - interval '30 days'
      and (expires_at is null or expires_at > now())
  )
  select jsonb_build_object(
    'total', (select count(*) from active),
    'updated_at', (select max(finished_at) from public.collector_runs where status in ('ok', 'partial')),
    'categories', (select coalesce(jsonb_object_agg(category, n), '{}'::jsonb) from (select category, count(*) n from active group by 1) c),
    'seniorities', (select coalesce(jsonb_object_agg(coalesce(seniority, 'unspecified'), n), '{}'::jsonb) from (select seniority, count(*) n from active group by 1) s),
    'work_modes', (select coalesce(jsonb_object_agg(work_mode, n), '{}'::jsonb) from (select work_mode, count(*) n from active group by 1) w),
    'countries', (select coalesce(jsonb_object_agg(c, n), '{}'::jsonb) from (select unnest(match_countries) c, count(*) n from active group by 1) x),
    'remote_unspecified', (select count(*) from active where remote_unspecified),
    'skills', (select coalesce(jsonb_agg(jsonb_build_array(s, n) order by n desc, s), '[]'::jsonb)
               from (select unnest(skills) s, count(*) n from active group by 1 order by 2 desc limit 200) k)
  );
$$;

-- Latest result per source for the status page.
create or replace view public.source_status
with (security_invoker = true)
as
  select distinct on (source_key)
    source_key, source, label, status, fetched, kept, dropped, field_fill, field_errors, duration_ms, error, created_at
  from public.source_runs
  order by source_key, created_at desc;

revoke all on public.source_status from public, anon, authenticated;
grant select on public.source_status to authenticated;

-- Lets a signed-in user permanently delete their account and all their data.
create or replace function public.delete_my_account()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  uid uuid := auth.uid();
begin
  if uid is null then
    raise exception 'not signed in';
  end if;
  delete from auth.users where id = uid;
end;
$$;

revoke all on function public.search_jobs(text, text[], text[], boolean, text[], text[], text[], integer, integer, integer) from public, anon;
revoke all on function public.job_facets() from public, anon;
revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.search_jobs(text, text[], text[], boolean, text[], text[], text[], integer, integer, integer) to authenticated;
grant execute on function public.job_facets() to authenticated;
grant execute on function public.delete_my_account() to authenticated;

-- ---------------------------------------------------------------------------
-- Maintenance (called by the collector after each run)
-- ---------------------------------------------------------------------------
create or replace function app_private.mark_duplicates()
returns integer
language plpgsql
set search_path = ''
as $$
declare
  changed integer;
begin
  with ranked as (
    select id, first_value(id) over (partition by dedupe_key order by source_priority desc, first_seen_at, id) as keeper
    from public.jobs
    where closed_at is null
  )
  update public.jobs j
     set duplicate_of = nullif(r.keeper, j.id)
    from ranked r
   where r.id = j.id
     and j.duplicate_of is distinct from nullif(r.keeper, j.id);
  get diagnostics changed = row_count;
  return changed;
end;
$$;

create or replace function app_private.cleanup(p_max_age_days integer default 30)
returns jsonb
language plpgsql
set search_path = ''
as $$
declare
  old_jobs integer;
  kept_saved integer;
  runs integer;
  empty_rows integer;
begin
  delete from public.user_jobs where not saved and not applied;
  get diagnostics empty_rows = row_count;

  -- Old or closed jobs nobody saved are removed. Saved/applied jobs are kept up to 90 days.
  delete from public.jobs j
   where (j.listed_at < now() - make_interval(days => p_max_age_days)
          or (j.closed_at is not null and j.closed_at < now() - interval '3 days')
          or (j.expires_at is not null and j.expires_at < now()))
     and not exists (select 1 from public.user_jobs u where u.job_id = j.id);
  get diagnostics old_jobs = row_count;

  delete from public.jobs where listed_at < now() - interval '90 days';
  get diagnostics kept_saved = row_count;

  delete from public.collector_runs where started_at < now() - interval '30 days';
  get diagnostics runs = row_count;

  return jsonb_build_object('jobs_deleted', old_jobs, 'saved_jobs_expired', kept_saved, 'runs_deleted', runs, 'empty_user_rows', empty_rows);
end;
$$;

revoke all on all functions in schema app_private from public, anon, authenticated;

-- CHECK constraints on profiles call these two validators as the signed-in user.
grant execute on function app_private.valid_person_name(text) to authenticated;
grant execute on function app_private.valid_profile_title(text) to authenticated;
