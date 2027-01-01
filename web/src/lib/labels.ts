export const CATEGORIES: Record<string, string> = {
  engineering: "Software Engineering",
  ai_ml: "AI & Machine Learning",
  data: "Data & Analytics",
  devops: "DevOps, SRE & Platform",
  security: "Security & DevSecOps",
  qa: "QA & Testing",
  infrastructure: "IT Infrastructure",
  support: "Technical Support",
  design: "Design (UX/UI)",
  product: "Product Management",
  management: "Engineering Management",
};

export const SENIORITIES: Record<string, string> = {
  intern: "Intern / Trainee",
  junior: "Junior / Entry",
  mid: "Mid-level",
  senior: "Senior",
  lead: "Lead / Staff / Principal",
  manager: "Manager / Director",
  unspecified: "Level not stated",
};

export const WORK_MODES: Record<string, string> = {
  remote: "Remote",
  hybrid: "Hybrid",
  onsite: "On-site (WFO)",
  unknown: "Not stated",
};

export const EU = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE"];

/** The countries shown first in the filter; EU members follow in a group. */
export const MAIN_COUNTRIES = ["IN", "US", "GB", "DE", "AE", "NZ", "RU"];

const regionNames = new Intl.DisplayNames(["en"], { type: "region" });

export function countryName(code: string): string {
  if (code === "AE") return "UAE";
  if (code === "GB") return "United Kingdom";
  if (code === "US") return "USA";
  try {
    return regionNames.of(code) ?? code;
  } catch {
    return code;
  }
}

export const SOURCE_LABELS: Record<string, { name: string; url?: string }> = {
  greenhouse: { name: "Greenhouse" },
  lever: { name: "Lever" },
  ashby: { name: "Ashby" },
  smartrecruiters: { name: "SmartRecruiters" },
  workable: { name: "Workable" },
  recruitee: { name: "Recruitee" },
  personio: { name: "Personio" },
  jsonld: { name: "Company careers page" },
  usajobs: { name: "USAJOBS", url: "https://www.usajobs.gov/" },
  arbeitnow: { name: "Arbeitnow", url: "https://www.arbeitnow.com/" },
  remoteok: { name: "Remote OK", url: "https://remoteok.com/" },
  himalayas: { name: "Himalayas", url: "https://himalayas.app/" },
  adzuna: { name: "Adzuna", url: "https://www.adzuna.com/" },
};

export const POSTED_WITHIN = [
  { days: 1, label: "Last 24 hours" },
  { days: 3, label: "Last 3 days" },
  { days: 7, label: "Last 7 days" },
  { days: 14, label: "Last 14 days" },
  { days: 30, label: "Last 30 days" },
];
