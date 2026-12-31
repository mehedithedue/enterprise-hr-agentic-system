import type { Policy, PolicyCategory, Readers } from "../../api/types";

export const CATEGORIES: Record<PolicyCategory, string> = {
  leave: "Leave",
  attendance: "Attendance",
  benefits: "Benefits",
  conduct: "Conduct",
  onboarding: "Onboarding",
  other: "Other",
};

export const READERS: Record<Readers, string> = {
  everyone: "Everyone",
  managers: "Managers and HR",
  hr: "Only HR",
};

/** The same groups, to start a sentence about what will change. */
export const WHO: Record<Readers, string> = {
  everyone: "Everyone",
  managers: "Only managers and HR",
  hr: "Only HR",
};

export const STATUSES: Record<Policy["status"], string> = {
  draft: "Draft",
  published: "Published",
  retired: "Retired",
};
