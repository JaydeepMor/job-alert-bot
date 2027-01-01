import { describe, expect, it } from "vitest";
import { activeFilterCount, EMPTY_FILTERS, parseFilters, serializeFilters } from "./filters";

describe("filters in the URL", () => {
  it("round-trips", () => {
    const filters = { ...EMPTY_FILTERS, q: "DevOps engineer", skills: ["Python", "C++"], countries: ["IN", "DE"], modes: ["remote"], days: 7 };
    expect(parseFilters(serializeFilters(filters))).toEqual(filters);
  });

  it("defaults to everything from the last 30 days", () => {
    expect(parseFilters("")).toEqual(EMPTY_FILTERS);
    expect(serializeFilters(EMPTY_FILTERS)).toBe("");
  });

  it("ignores unsafe or invalid values", () => {
    const f = parseFilters("countries=IN,xx,<script>&skills=%3Cimg%20onerror%3D1%3E,Go&days=999&q=" + "a".repeat(300));
    expect(f.countries).toEqual(["IN"]);
    expect(f.skills).toEqual(["Go"]);
    expect(f.days).toBe(30);
    expect(f.q.length).toBe(100);
  });

  it("counts active filters", () => {
    expect(activeFilterCount({ ...EMPTY_FILTERS, countries: ["IN"], includeUnspecifiedRemote: false, days: 3 })).toBe(3);
  });
});
