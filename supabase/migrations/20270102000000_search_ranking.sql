-- Better title matching and country-aware ranking for search_jobs.
--
-- * Level words (senior, lead, junior, ...) are ignored when matching titles, because the
--   experience-level filter covers them: "Senior DevOps Engineer" now finds every DevOps
--   engineer job, with senior ones ranked first.
-- * Ranking: title match strength, then matching skills, then jobs located in the selected
--   countries before region-wide remote jobs, then newest first.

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
      nullif(btrim(regexp_replace(left(coalesce(p_query, ''), 100), '\s+', ' ', 'g')), '') as q,
      case when p_skills is null or cardinality(p_skills) = 0 then null else p_skills[1:20] end as skills,
      case when p_countries is null or cardinality(p_countries) = 0 then null else p_countries end as countries,
      case when p_work_modes is null or cardinality(p_work_modes) = 0 then null else p_work_modes end as modes,
      case when p_categories is null or cardinality(p_categories) = 0 then null else p_categories end as categories,
      case when p_seniorities is null or cardinality(p_seniorities) = 0 then null else p_seniorities end as levels,
      greatest(1, least(coalesce(p_days, 30), 30)) as days,
      greatest(1, least(coalesce(p_limit, 30), 100)) as lim,
      greatest(0, least(coalesce(p_offset, 0), 5000)) as off
  ),
  words as (
    select p.*,
      nullif(btrim(regexp_replace(regexp_replace(p.q,
        '\m(senior|sr|snr|junior|jr|lead|staff|principal|mid|intern|internship|trainee|graduate|head|associate|i|ii|iii|iv)\M\.?',
        ' ', 'gi'), '\s+', ' ', 'g')), '') as core
    from params p
  ),
  q as (
    select w.*,
      case when w.q is null then null else websearch_to_tsquery('simple'::regconfig, coalesce(w.core, w.q)) end as tsq,
      case when w.q is null then null
           else '%' || replace(replace(replace(w.q, '\', '\\'), '%', '\%'), '_', '\_') || '%' end as pattern,
      case when w.core is null then null
           else '%' || replace(replace(replace(w.core, '\', '\\'), '%', '\%'), '_', '\_') || '%' end as core_pattern
    from words w
  ),
  matched as (
    select j.*,
      (case when q.q is null then 0
            when j.title ilike q.pattern then 3
            when q.core_pattern is not null and j.title ilike q.core_pattern then 2
            else 1 end)::real as title_rank,
      (case when q.skills is null then 0
            else (select count(*) from unnest(j.skills) s where s = any(q.skills)) end)::integer as skill_matches,
      (case when q.countries is null then 0
            when j.countries && q.countries then 2
            when j.match_countries && q.countries then 1
            else 0 end) as country_rank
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
  order by m.title_rank desc, m.skill_matches desc, m.country_rank desc, m.listed_at desc, m.id
  limit (select lim from params) offset (select off from params);
$$;
