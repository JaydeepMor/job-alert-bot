import { describe, expect, it } from "vitest";
import { ageLabel } from "./time";

describe("age label", () => {
  const now = Date.parse("2027-01-10T12:00:00Z");
  it("shows Today and days", () => {
    expect(ageLabel("2027-01-10T01:00:00Z", now)).toBe("Today");
    expect(ageLabel("2027-01-08T11:00:00Z", now)).toBe("2d");
  });
});
