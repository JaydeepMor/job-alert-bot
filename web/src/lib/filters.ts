/** Job filters, kept in the URL hash so a search can be bookmarked or shared. */
export interface Filters {
  q: string;
  skills: string[];
  countries: string[];
  includeUnspecifiedRemote: boolean;
  modes: string[];
  categories: string[];
  levels: string[];
  days: number;
}

export const EMPTY_FILTERS: Filters = {
  q: "",
  skills: [],
  countries: [],
  includeUnspecifiedRemote: false,
  modes: [],
  categories: [],
  levels: [],
  days: 30,
};

const LIST_KEYS = ["skills", "countries", "modes", "categories", "levels"] as const;
const MAX_ITEMS = 20;
const SAFE_ITEM = /^[\p{L}\p{N} .+#/&()_-]{1,40}$/u;

function list(value: string | null): string[] {
  if (!value) return [];
  return [...new Set(value.split(",").map((v) => v.trim()).filter((v) => SAFE_ITEM.test(v)))].slice(0, MAX_ITEMS);
}

export function parseFilters(search: string): Filters {
  const params = new URLSearchParams(search);
  const days = Number(params.get("days"));
  return {
    q: (params.get("q") ?? "").slice(0, 100),
    skills: list(params.get("skills")),
    countries: list(params.get("countries")).filter((c) => /^[A-Z]{2}$/.test(c)),
    includeUnspecifiedRemote: params.get("unspecified") === "1",
    modes: list(params.get("modes")),
    categories: list(params.get("categories")),
    levels: list(params.get("levels")),
    days: [1, 3, 7, 14, 30].includes(days) ? days : 30,
  };
}

export function serializeFilters(filters: Filters): string {
  const params = new URLSearchParams();
  if (filters.q.trim()) params.set("q", filters.q.trim());
  for (const key of LIST_KEYS) {
    if (filters[key].length) params.set(key, filters[key].join(","));
  }
  if (filters.includeUnspecifiedRemote) params.set("unspecified", "1");
  if (filters.days !== 30) params.set("days", String(filters.days));
  return params.toString();
}

export function activeFilterCount(filters: Filters): number {
  return (
    filters.skills.length +
    filters.countries.length +
    filters.modes.length +
    filters.categories.length +
    filters.levels.length +
    (filters.days !== 30 ? 1 : 0) +
    (filters.includeUnspecifiedRemote ? 1 : 0)
  );
}
