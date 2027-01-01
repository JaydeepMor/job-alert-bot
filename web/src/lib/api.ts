import type { Filters } from "./filters";
import { supabase } from "./supabase";

export interface Job {
  id: string;
  title: string;
  company: string;
  url: string;
  location: string | null;
  countries: string[];
  remote_label: string | null;
  work_mode: "remote" | "hybrid" | "onsite" | "unknown";
  posted_at: string | null;
  listed_at: string;
  date_estimated: boolean;
  snippet: string | null;
  employment_type: string | null;
  salary: string | null;
  category: string;
  seniority: string | null;
  skills: string[];
  source: string;
  saved: boolean;
  applied: boolean;
  closed?: boolean;
  total_count?: number;
}

export interface Facets {
  total: number;
  updated_at: string | null;
  categories: Record<string, number>;
  seniorities: Record<string, number>;
  work_modes: Record<string, number>;
  countries: Record<string, number>;
  remote_unspecified: number;
  skills: [string, number][];
}

export interface Profile {
  id: string;
  email: string | null;
  full_name: string | null;
  profile_title: string | null;
  phone_e164: string | null;
  phone_country: string | null;
  avatar_url: string | null;
  onboarded_at: string | null;
}

export interface SourceStatus {
  source_key: string;
  source: string;
  label: string;
  status: "ok" | "partial" | "failed" | "skipped";
  fetched: number;
  kept: number;
  dropped: Record<string, number>;
  field_fill: Record<string, number>;
  error: string | null;
  created_at: string;
}

export interface CollectorRun {
  id: string;
  started_at: string;
  finished_at: string | null;
  status: string;
  totals: Record<string, number | string>;
}

export const PAGE_SIZE = 30;

function fail(error: { message: string } | null, action: string): void {
  if (error) throw new Error(`Couldn't ${action}: ${error.message}`);
}

export async function searchJobs(filters: Filters, offset: number): Promise<{ jobs: Job[]; total: number }> {
  const { data, error } = await supabase.rpc("search_jobs", {
    p_query: filters.q.trim() || null,
    p_skills: filters.skills.length ? filters.skills : null,
    p_countries: filters.countries.length ? filters.countries : null,
    p_include_unspecified_remote: filters.includeUnspecifiedRemote,
    p_work_modes: filters.modes.length ? filters.modes : null,
    p_categories: filters.categories.length ? filters.categories : null,
    p_seniorities: filters.levels.length ? filters.levels : null,
    p_days: filters.days,
    p_limit: PAGE_SIZE,
    p_offset: offset,
  });
  fail(error, "load jobs");
  const jobs = (data ?? []) as Job[];
  return { jobs, total: Number(jobs[0]?.total_count ?? 0) };
}

export async function loadFacets(): Promise<Facets> {
  const { data, error } = await supabase.rpc("job_facets");
  fail(error, "load filter options");
  return data as Facets;
}

const JOB_FIELDS =
  "id,title,company,url,location,countries,remote_label,work_mode,posted_at,listed_at,snippet,employment_type,salary,category,seniority,skills,source,closed_at,expires_at";

export async function loadMyJobs(kind: "saved" | "applied"): Promise<Job[]> {
  const { data, error } = await supabase
    .from("user_jobs")
    .select(`saved,applied,updated_at,job:jobs(${JOB_FIELDS})`)
    .eq(kind, true)
    .order("updated_at", { ascending: false })
    .limit(500);
  fail(error, `load ${kind} jobs`);
  type Row = { saved: boolean; applied: boolean; job: (Omit<Job, "saved" | "applied"> & { closed_at: string | null; expires_at: string | null }) | null };
  return ((data ?? []) as unknown as Row[])
    .filter((row) => row.job)
    .map((row) => {
      const job = row.job!;
      const expired = job.expires_at ? new Date(job.expires_at) < new Date() : false;
      return {
        ...job,
        date_estimated: job.posted_at === null,
        saved: row.saved,
        applied: row.applied,
        closed: Boolean(job.closed_at) || expired,
      };
    });
}

export async function setJobState(jobId: string, state: { saved: boolean; applied: boolean }): Promise<void> {
  if (!state.saved && !state.applied) {
    const { error } = await supabase.from("user_jobs").delete().eq("job_id", jobId);
    fail(error, "update the job");
    return;
  }
  const { error } = await supabase
    .from("user_jobs")
    .upsert({ job_id: jobId, saved: state.saved, applied: state.applied }, { onConflict: "user_id,job_id" });
  fail(error, "update the job");
}

export async function loadProfile(userId: string): Promise<Profile | null> {
  const { data, error } = await supabase
    .from("profiles")
    .select("id,email,full_name,profile_title,phone_e164,phone_country,avatar_url,onboarded_at")
    .eq("id", userId)
    .maybeSingle();
  fail(error, "load your profile");
  return data as Profile | null;
}

export async function saveProfile(
  userId: string,
  values: { full_name: string; profile_title: string | null; phone_e164: string | null; phone_country: string | null },
): Promise<Profile> {
  const { data, error } = await supabase
    .from("profiles")
    .update(values)
    .eq("id", userId)
    .select("id,email,full_name,profile_title,phone_e164,phone_country,avatar_url,onboarded_at")
    .single();
  fail(error, "save your profile");
  return data as Profile;
}

export async function deleteAccount(): Promise<void> {
  const { error } = await supabase.rpc("delete_my_account");
  fail(error, "delete your account");
  await supabase.auth.signOut({ scope: "local" });
}

export async function loadStatus(): Promise<{ sources: SourceStatus[]; runs: CollectorRun[] }> {
  const [sources, runs] = await Promise.all([
    supabase.from("source_status").select("*").order("label"),
    supabase.from("collector_runs").select("*").order("started_at", { ascending: false }).limit(10),
  ]);
  fail(sources.error, "load source status");
  fail(runs.error, "load recent runs");
  return { sources: (sources.data ?? []) as SourceStatus[], runs: (runs.data ?? []) as CollectorRun[] };
}
