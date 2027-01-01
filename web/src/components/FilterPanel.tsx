import { useId, useState, type ReactNode } from "react";
import type { Facets } from "../lib/api";
import { EMPTY_FILTERS, type Filters } from "../lib/filters";
import { CATEGORIES, countryName, EU, MAIN_COUNTRIES, POSTED_WITHIN, SENIORITIES, WORK_MODES } from "../lib/labels";

interface Props {
  filters: Filters;
  facets: Facets | null;
  onChange: (next: Filters) => void;
}

function toggle(list: string[], value: string): string[] {
  return list.includes(value) ? list.filter((v) => v !== value) : [...list, value];
}

function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="border-t border-line pt-4 first:border-t-0 first:pt-0 dark:border-night-line">
      <fieldset>
        <legend className="mb-2 text-sm font-bold">{title}</legend>
        {children}
      </fieldset>
    </div>
  );
}

function Check({ label, count, checked, onChange }: { label: string; count?: number; checked: boolean; onChange: () => void }) {
  return (
    <label className="flex cursor-pointer items-center gap-2.5 rounded-md py-1 text-sm">
      <input type="checkbox" checked={checked} onChange={onChange} className="size-4 accent-ink dark:accent-signal" />
      <span className="flex-1">{label}</span>
      {count !== undefined && <span className="muted text-xs tabular-nums">{count.toLocaleString()}</span>}
    </label>
  );
}

export function FilterPanel({ filters, facets, onChange }: Props) {
  const [skillText, setSkillText] = useState("");
  const [showEu, setShowEu] = useState(filters.countries.some((c) => EU.includes(c) && c !== "DE"));
  const skillListId = useId();
  const set = (patch: Partial<Filters>) => onChange({ ...filters, ...patch });

  const addSkill = (raw: string) => {
    const known = facets?.skills.find(([name]) => name.toLowerCase() === raw.trim().toLowerCase());
    const value = known ? known[0] : raw.trim();
    if (value && !filters.skills.includes(value) && filters.skills.length < 20) set({ skills: [...filters.skills, value] });
    setSkillText("");
  };

  const euAll = EU.filter((c) => c !== "DE");
  const euCount = (code: string) => facets?.countries[code] ?? 0;

  return (
    <div className="space-y-4">
      <Group title="Skills and languages">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addSkill(skillText);
          }}
          className="flex gap-2"
        >
          <input
            className="field py-1.5 text-sm"
            list={skillListId}
            value={skillText}
            onChange={(e) => setSkillText(e.target.value.slice(0, 40))}
            placeholder="e.g. Python, React, AWS"
            aria-label="Add a skill"
          />
          <button type="submit" className="btn-quiet py-1.5" disabled={!skillText.trim()}>
            Add
          </button>
          <datalist id={skillListId}>
            {facets?.skills.map(([name]) => <option key={name} value={name} />)}
          </datalist>
        </form>
        {filters.skills.length > 0 && (
          <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Selected skills">
            {filters.skills.map((skill) => (
              <li key={skill}>
                <button type="button" className="chip border-ink text-ink dark:border-night-ink dark:text-night-ink" onClick={() => set({ skills: filters.skills.filter((s) => s !== skill) })}>
                  {skill} <span aria-hidden="true">×</span>
                  <span className="sr-only">remove</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        <p className="muted mt-2 text-xs">Jobs matching more of your skills rank higher.</p>
      </Group>

      <Group title="Country">
        {MAIN_COUNTRIES.map((code) => (
          <Check key={code} label={countryName(code)} count={facets?.countries[code]} checked={filters.countries.includes(code)} onChange={() => set({ countries: toggle(filters.countries, code) })} />
        ))}
        <Check
          label="Rest of the EU"
          checked={euAll.every((c) => filters.countries.includes(c))}
          onChange={() => {
            const all = euAll.every((c) => filters.countries.includes(c));
            set({ countries: all ? filters.countries.filter((c) => !euAll.includes(c)) : [...new Set([...filters.countries, ...euAll])] });
          }}
        />
        <button type="button" className="ml-6 text-xs font-semibold underline underline-offset-2" aria-expanded={showEu} onClick={() => setShowEu((v) => !v)}>
          {showEu ? "Hide EU countries" : "Choose EU countries"}
        </button>
        {showEu && (
          <div className="mt-1 ml-6 grid grid-cols-1 gap-x-3 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
            {euAll
              .map((code) => ({ code, name: countryName(code) }))
              .sort((a, b) => a.name.localeCompare(b.name))
              .map(({ code, name }) => (
                <Check key={code} label={name} count={euCount(code)} checked={filters.countries.includes(code)} onChange={() => set({ countries: toggle(filters.countries, code) })} />
              ))}
          </div>
        )}
        <div className="mt-2 rounded-md bg-ink/[0.04] p-2 dark:bg-white/[0.04]">
          <Check
            label="Include remote jobs that don't say which countries"
            count={facets?.remote_unspecified}
            checked={filters.includeUnspecifiedRemote}
            onChange={() => set({ includeUnspecifiedRemote: !filters.includeUnspecifiedRemote })}
          />
        </div>
      </Group>

      <Group title="Work mode">
        {(["remote", "hybrid", "onsite", "unknown"] as const).map((mode) => (
          <Check key={mode} label={WORK_MODES[mode] ?? mode} count={facets?.work_modes[mode]} checked={filters.modes.includes(mode)} onChange={() => set({ modes: toggle(filters.modes, mode) })} />
        ))}
      </Group>

      <Group title="Role">
        {Object.entries(CATEGORIES).map(([key, label]) => (
          <Check key={key} label={label} count={facets?.categories[key]} checked={filters.categories.includes(key)} onChange={() => set({ categories: toggle(filters.categories, key) })} />
        ))}
      </Group>

      <Group title="Experience level">
        {Object.entries(SENIORITIES).map(([key, label]) => (
          <Check key={key} label={label} count={facets?.seniorities[key]} checked={filters.levels.includes(key)} onChange={() => set({ levels: toggle(filters.levels, key) })} />
        ))}
        <p className="muted mt-1 text-xs">Worked out from the job title, so it can be wrong.</p>
      </Group>

      <Group title="Posted">
        <select className="field py-1.5 text-sm" value={filters.days} onChange={(e) => set({ days: Number(e.target.value) })} aria-label="Posted within">
          {POSTED_WITHIN.map((o) => (
            <option key={o.days} value={o.days}>
              {o.label}
            </option>
          ))}
        </select>
      </Group>

      <button type="button" className="btn-quiet w-full" onClick={() => onChange({ ...EMPTY_FILTERS, q: filters.q })}>
        Clear filters
      </button>
    </div>
  );
}
