-- The website saves a job with an upsert (INSERT ... ON CONFLICT DO UPDATE), which also
-- assigns job_id. Users can only ever touch their own rows (RLS), so this is safe.
grant update (job_id, saved, applied) on public.user_jobs to authenticated;
