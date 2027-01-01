import { useState } from "react";
import type { Job } from "../lib/api";
import { CATEGORIES, SENIORITIES, SOURCE_LABELS, WORK_MODES } from "../lib/labels";
import { ageDays, ageLabel, formatDate } from "../lib/time";
import { Icon } from "./Icon";

interface Props {
  job: Job;
  busy: boolean;
  onChange: (job: Job, next: { saved: boolean; applied: boolean }) => void;
}

const MODE_STYLES: Record<string, string> = {
  remote: "border-applied/40 text-applied dark:border-applied/60 dark:text-[#5fd1bd]",
  hybrid: "border-signal-ink/40 text-signal-ink dark:border-signal/50 dark:text-signal",
  onsite: "",
  unknown: "",
};

export function JobRow({ job, busy, onChange }: Props) {
  const [expanded, setExpanded] = useState(false);
  const days = ageDays(job.listed_at);
  const fresh = days <= 3;
  const source = SOURCE_LABELS[job.source];
  const rawPlace = job.work_mode === "remote" && job.remote_label ? job.remote_label : job.location;
  // "Remote" next to a "Remote" badge says the same thing twice.
  const place = rawPlace && rawPlace.trim().toLowerCase() === "remote" ? null : rawPlace;

  return (
    <article className="surface grid grid-cols-[4.5rem_1fr] gap-x-4 gap-y-3 rounded-xl p-4 sm:grid-cols-[5.5rem_1fr_auto] sm:p-5" aria-labelledby={`t-${job.id}`}>
      <div className="row-span-2 border-r border-line pr-3 text-right sm:row-span-1 dark:border-night-line">
        <p
          className={`leading-none font-bold tabular-nums ${days === 0 ? "text-2xl sm:text-[1.7rem]" : "text-3xl sm:text-4xl"} ${
            fresh ? "text-signal-ink dark:text-signal" : "text-ink dark:text-night-ink"
          }`}
        >
          {ageLabel(job.listed_at)}
        </p>
        <p className="muted mt-1.5 text-xs" title={job.date_estimated ? "The source gives no date; this is when Job Alert Bot first saw it." : `Posted ${formatDate(job.listed_at)}`}>
          {job.date_estimated ? "first seen" : "posted"}
        </p>
      </div>

      <div className="min-w-0">
        <h3 id={`t-${job.id}`} className="text-lg leading-snug font-bold break-words">
          {job.title}
        </h3>
        <p className="mt-0.5 font-semibold text-ink-soft dark:text-night-soft">{job.company}</p>

        <div className="mt-2 flex flex-wrap items-center gap-1.5 text-sm">
          {place && (
            <span className="inline-flex items-center gap-1">
              <Icon name="pin" className="size-3.5 shrink-0 opacity-70" />
              <span className="break-words">{place}</span>
            </span>
          )}
          <span className={`chip ${MODE_STYLES[job.work_mode]}`}>{WORK_MODES[job.work_mode]}</span>
          {job.employment_type && <span className="chip">{job.employment_type}</span>}
          {job.seniority && <span className="chip">{SENIORITIES[job.seniority]}</span>}
          {job.salary && <span className="chip">{job.salary}</span>}
          {job.closed && <span className="chip border-danger/40 text-danger">No longer listed</span>}
        </div>

        {job.snippet && (
          <div className="mt-3">
            <p className={`muted text-[0.95rem] leading-relaxed ${expanded ? "" : "line-clamp-2"}`}>{job.snippet}</p>
            {job.snippet.length > 160 && (
              <button type="button" onClick={() => setExpanded((v) => !v)} className="mt-1 text-sm font-semibold underline underline-offset-2" aria-expanded={expanded}>
                {expanded ? "Show less" : "Show more"}
              </button>
            )}
          </div>
        )}

        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <span className="text-xs font-semibold">{CATEGORIES[job.category] ?? job.category}</span>
          {job.skills.slice(0, 8).map((skill) => (
            <span key={skill} className="rounded bg-ink/[0.06] px-1.5 py-0.5 text-xs dark:bg-white/[0.07]">
              {skill}
            </span>
          ))}
        </div>
        <p className="muted mt-2 text-xs">
          {source?.url ? (
            <>
              Listed on{" "}
              <a href={source.url} target="_blank" rel="noopener" className="underline underline-offset-2">
                {source.name}
              </a>
            </>
          ) : (
            <>From the company's {source?.name ?? job.source} job board</>
          )}
        </p>
      </div>

      <div className="col-span-2 grid grid-cols-3 gap-2 sm:col-span-1 sm:flex sm:w-36 sm:flex-col">
        <a href={job.url} target="_blank" rel="noopener" className="btn-primary px-2">
          Apply
          <Icon name="external" className="size-3.5" />
          <span className="sr-only">(opens the employer's site in a new tab)</span>
        </a>
        <button
          type="button"
          className={`btn-quiet px-2 ${job.saved ? "border-ink dark:border-night-ink" : ""}`}
          aria-pressed={job.saved}
          disabled={busy}
          onClick={() => onChange(job, { saved: !job.saved, applied: job.applied })}
        >
          <Icon name="bookmark" className={`size-4 ${job.saved ? "fill-current" : ""}`} />
          {job.saved ? "Saved" : "Save"}
        </button>
        <button
          type="button"
          className={`btn-quiet px-2 ${job.applied ? "border-applied text-applied dark:border-[#5fd1bd] dark:text-[#5fd1bd]" : ""}`}
          aria-pressed={job.applied}
          disabled={busy}
          onClick={() => onChange(job, { saved: job.saved, applied: !job.applied })}
        >
          <Icon name="check" />
          {job.applied ? "Applied" : "I applied"}
        </button>
      </div>
    </article>
  );
}
