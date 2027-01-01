import { useCallback, useEffect, useRef, useState } from "react";
import { FilterPanel } from "../components/FilterPanel";
import { Icon } from "../components/Icon";
import { JobRow } from "../components/JobRow";
import { loadFacets, PAGE_SIZE, searchJobs, setJobState, type Facets, type Job } from "../lib/api";
import { activeFilterCount, type Filters } from "../lib/filters";
import { formatDateTime } from "../lib/time";

interface Props {
  filters: Filters;
  onFilters: (next: Filters) => void;
  onError: (message: string) => void;
  prefilledFromProfile: boolean;
}

export function JobsView({ filters, onFilters, onError, prefilledFromProfile }: Props) {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [facets, setFacets] = useState<Facets | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [drawer, setDrawer] = useState(false);
  const [query, setQuery] = useState(filters.q);
  const request = useRef(0);

  useEffect(() => setQuery(filters.q), [filters.q]);

  // Mobile filter sheet: close with Escape and stop the page behind it from scrolling.
  useEffect(() => {
    if (!drawer) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setDrawer(false);
    document.addEventListener("keydown", onKey);
    document.documentElement.classList.add("overflow-hidden");
    return () => {
      document.removeEventListener("keydown", onKey);
      document.documentElement.classList.remove("overflow-hidden");
    };
  }, [drawer]);

  useEffect(() => {
    loadFacets().then(setFacets).catch((e: Error) => onError(e.message));
  }, [onError]);

  useEffect(() => {
    const id = ++request.current;
    setLoading(true);
    searchJobs(filters, 0)
      .then(({ jobs: rows, total: count }) => {
        if (id !== request.current) return;
        setJobs(rows);
        setTotal(count);
      })
      .catch((e: Error) => id === request.current && onError(e.message))
      .finally(() => id === request.current && setLoading(false));
  }, [filters, onError]);

  const loadMore = async () => {
    setLoadingMore(true);
    try {
      const { jobs: rows } = await searchJobs(filters, jobs.length);
      setJobs((prev) => [...prev, ...rows.filter((r) => !prev.some((p) => p.id === r.id))]);
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setLoadingMore(false);
    }
  };

  const updateJob = useCallback(
    async (job: Job, next: { saved: boolean; applied: boolean }) => {
      setBusyId(job.id);
      setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, ...next } : j)));
      try {
        await setJobState(job.id, next);
      } catch (e) {
        setJobs((prev) => prev.map((j) => (j.id === job.id ? { ...j, saved: job.saved, applied: job.applied } : j)));
        onError((e as Error).message);
      } finally {
        setBusyId(null);
      }
    },
    [onError],
  );

  const activeCount = activeFilterCount(filters);
  const submitSearch = (e: React.FormEvent) => {
    e.preventDefault();
    onFilters({ ...filters, q: query.slice(0, 100) });
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[18rem_1fr]">
      <aside className="hidden lg:block" aria-label="Filters">
        <div className="surface sticky top-20 max-h-[calc(100vh-6rem)] overflow-y-auto rounded-xl p-4">
          <FilterPanel filters={filters} facets={facets} onChange={onFilters} />
        </div>
      </aside>

      <section aria-labelledby="results-heading" className="min-w-0">
        <form onSubmit={submitSearch} role="search" className="flex gap-2">
          <label className="relative flex-1">
            <span className="sr-only">Job title</span>
            <Icon name="search" className="muted pointer-events-none absolute top-1/2 left-3 size-5 -translate-y-1/2" />
            <input
              className="field py-2.5 pl-10 text-base"
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Job title"
              maxLength={100}
            />
          </label>
          <button type="submit" className="btn-primary px-4">
            Search
          </button>
          <button type="button" className="btn-quiet lg:hidden" onClick={() => setDrawer(true)} aria-haspopup="dialog">
            <Icon name="filter" />
            Filters{activeCount ? ` (${activeCount})` : ""}
          </button>
        </form>

        <div className="mt-4 flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="results-heading" className="text-xl font-bold" aria-live="polite">
            {loading ? "Searching…" : `${total.toLocaleString()} ${total === 1 ? "job" : "jobs"}`}
          </h2>
          {facets?.updated_at && <p className="muted text-sm">Updated {formatDateTime(facets.updated_at)}</p>}
        </div>
        {prefilledFromProfile && filters.q && (
          <p className="muted mt-1 text-sm">
            Showing jobs matching your profile title.{" "}
            <button type="button" className="font-semibold underline underline-offset-2" onClick={() => onFilters({ ...filters, q: "" })}>
              Show all jobs
            </button>
          </p>
        )}

        <div className="mt-4 space-y-3">
          {!loading && jobs.length === 0 && (
            <div className="surface rounded-xl p-6">
              <p className="font-semibold">No jobs match these filters.</p>
              <p className="muted mt-1 text-sm">Try a shorter job title, fewer skills, or a longer posting period.</p>
            </div>
          )}
          {jobs.map((job) => (
            <JobRow key={job.id} job={job} busy={busyId === job.id} onChange={updateJob} />
          ))}
        </div>

        {!loading && jobs.length < total && (
          <div className="mt-6 flex justify-center">
            <button type="button" className="btn-quiet px-6" onClick={loadMore} disabled={loadingMore}>
              {loadingMore ? "Loading…" : `Show ${Math.min(PAGE_SIZE, total - jobs.length)} more`}
            </button>
          </div>
        )}
      </section>

      {drawer && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Filters">
          <button type="button" className="absolute inset-0 bg-ink/50" aria-label="Close filters" onClick={() => setDrawer(false)} />
          <div className="absolute inset-x-0 bottom-0 max-h-[88vh] overflow-y-auto rounded-t-2xl bg-panel p-5 dark:bg-night-panel">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-bold">Filters</h2>
              <button type="button" className="btn-quiet" onClick={() => setDrawer(false)}>
                Show {total.toLocaleString()} jobs
              </button>
            </div>
            <FilterPanel filters={filters} facets={facets} onChange={onFilters} />
          </div>
        </div>
      )}
    </div>
  );
}
