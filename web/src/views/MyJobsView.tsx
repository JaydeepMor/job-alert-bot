import { useCallback, useEffect, useState } from "react";
import { JobRow } from "../components/JobRow";
import { loadMyJobs, setJobState, type Job } from "../lib/api";

interface Props {
  kind: "saved" | "applied";
  onError: (message: string) => void;
  onBrowse: () => void;
}

export function MyJobsView({ kind, onError, onBrowse }: Props) {
  const [jobs, setJobs] = useState<Job[] | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  useEffect(() => {
    setJobs(null);
    loadMyJobs(kind)
      .then(setJobs)
      .catch((e: Error) => {
        onError(e.message);
        setJobs([]);
      });
  }, [kind, onError]);

  const updateJob = useCallback(
    async (job: Job, next: { saved: boolean; applied: boolean }) => {
      setBusyId(job.id);
      try {
        await setJobState(job.id, next);
        setJobs((prev) => (prev ?? []).map((j) => (j.id === job.id ? { ...j, ...next } : j)));
      } catch (e) {
        onError((e as Error).message);
      } finally {
        setBusyId(null);
      }
    },
    [onError],
  );

  const visible = (jobs ?? []).filter((j) => (kind === "saved" ? j.saved : j.applied));
  return (
    <section aria-labelledby="my-jobs-heading" className="mx-auto max-w-4xl">
      <h2 id="my-jobs-heading" className="text-2xl font-bold">
        {kind === "saved" ? "Saved jobs" : "Jobs you applied to"}
      </h2>
      <p className="muted mt-1 text-sm">
        {kind === "saved"
          ? "Saved jobs stay here for up to 90 days, even after they leave the main list."
          : "Mark a job as applied to keep track of where you've sent applications."}
      </p>
      <div className="mt-5 space-y-3">
        {jobs === null && <p className="muted">Loading…</p>}
        {jobs !== null && visible.length === 0 && (
          <div className="surface rounded-xl p-6">
            <p className="font-semibold">{kind === "saved" ? "You haven't saved any jobs yet." : "You haven't marked any jobs as applied yet."}</p>
            <button type="button" className="btn-primary mt-3" onClick={onBrowse}>
              Browse jobs
            </button>
          </div>
        )}
        {visible.map((job) => (
          <JobRow key={job.id} job={job} busy={busyId === job.id} onChange={updateJob} />
        ))}
      </div>
    </section>
  );
}
