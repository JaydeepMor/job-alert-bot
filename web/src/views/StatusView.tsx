import { useEffect, useMemo, useState } from "react";
import { loadStatus, type CollectorRun, type SourceStatus } from "../lib/api";
import { formatDateTime } from "../lib/time";

const STATUS_STYLE: Record<string, string> = {
  ok: "text-applied dark:text-[#5fd1bd]",
  partial: "text-signal-ink dark:text-signal",
  failed: "text-danger",
  skipped: "muted",
};
const STATUS_LABEL: Record<string, string> = { ok: "Working", partial: "Partly working", failed: "Failed", skipped: "Skipped" };
const WATCHED_FIELDS = ["location", "posted_at", "description"];

export function StatusView({ onError }: { onError: (message: string) => void }) {
  const [sources, setSources] = useState<SourceStatus[] | null>(null);
  const [runs, setRuns] = useState<CollectorRun[]>([]);
  const [onlyProblems, setOnlyProblems] = useState(false);

  useEffect(() => {
    loadStatus()
      .then((data) => {
        setSources(data.sources);
        setRuns(data.runs);
      })
      .catch((e: Error) => onError(e.message));
  }, [onError]);

  const problems = useMemo(() => (sources ?? []).filter((s) => s.status !== "ok"), [sources]);
  const shown = onlyProblems ? problems : (sources ?? []);
  const last = runs[0];

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <section aria-labelledby="status-heading">
        <h2 id="status-heading" className="text-2xl font-bold">
          Source status
        </h2>
        <p className="muted mt-1 max-w-prose text-sm">
          Jobs are collected once a day at 08:00 IST. When a website changes, its source may fail or lose a field. This page shows it so it can be fixed.{" "}
          <a className="underline underline-offset-2" href="https://github.com/JaydeepMor/job-alert-bot/issues" target="_blank" rel="noopener">
            Report a problem on GitHub
          </a>
          .
        </p>
      </section>

      {last && (
        <section className="surface grid gap-4 rounded-xl p-5 sm:grid-cols-4" aria-label="Last run">
          <div>
            <p className="muted text-sm">Last run</p>
            <p className="font-bold">{formatDateTime(last.started_at)}</p>
          </div>
          <div>
            <p className="muted text-sm">Result</p>
            <p className={`font-bold ${STATUS_STYLE[last.status] ?? ""}`}>{STATUS_LABEL[last.status] ?? last.status}</p>
          </div>
          <div>
            <p className="muted text-sm">Sources working</p>
            <p className="font-bold tabular-nums">
              {String(last.totals.sources_ok ?? "–")} of {String(last.totals.sources ?? "–")}
            </p>
          </div>
          <div>
            <p className="muted text-sm">Jobs kept</p>
            <p className="font-bold tabular-nums">{Number(last.totals.jobs_unique ?? 0).toLocaleString()}</p>
          </div>
        </section>
      )}

      <section aria-label="Sources" className="surface overflow-hidden rounded-xl">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line p-4 dark:border-night-line">
          <p className="font-semibold">
            {sources ? `${sources.length} sources, ${problems.length} with problems` : "Loading…"}
          </p>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={onlyProblems} onChange={() => setOnlyProblems((v) => !v)} className="size-4 accent-ink dark:accent-signal" />
            Only show problems
          </label>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="muted">
              <tr>
                <th scope="col" className="px-4 py-2 font-semibold">Source</th>
                <th scope="col" className="px-4 py-2 font-semibold">Status</th>
                <th scope="col" className="px-4 py-2 text-right font-semibold">Fetched</th>
                <th scope="col" className="px-4 py-2 text-right font-semibold">Kept</th>
                <th scope="col" className="px-4 py-2 font-semibold">Notes</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((s) => {
                const weak = WATCHED_FIELDS.filter((f) => s.fetched > 5 && (s.field_fill[f] ?? 1) < 0.5 && f in s.field_fill);
                return (
                  <tr key={s.source_key} className="border-t border-line align-top dark:border-night-line">
                    <td className="px-4 py-2.5 font-medium">{s.label}</td>
                    <td className={`px-4 py-2.5 font-semibold whitespace-nowrap ${STATUS_STYLE[s.status]}`}>{STATUS_LABEL[s.status]}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{s.fetched.toLocaleString()}</td>
                    <td className="px-4 py-2.5 text-right tabular-nums">{s.kept.toLocaleString()}</td>
                    <td className="muted px-4 py-2.5">
                      {s.error ?? (weak.length ? `Often missing: ${weak.join(", ").replace("posted_at", "posted date")}` : "")}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
