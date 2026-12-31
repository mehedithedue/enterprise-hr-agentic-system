/** Built from its parts: `new Date("2027-03-31")` is midnight UTC, still the 30th in Toronto. */
function localDate(isoDate: string): Date {
  const [year = 0, month = 1, day = 1] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day);
}

/** `2027-03-31` as "March 31, 2027" */
export const fullDate = (isoDate: string) =>
  localDate(isoDate).toLocaleDateString("en-CA", { year: "numeric", month: "long", day: "numeric" });

/** `2027-03-31` as "March 31" */
export const dayAndMonth = (isoDate: string) =>
  localDate(isoDate).toLocaleDateString("en-CA", { month: "long", day: "numeric" });

/** `2026-12` as "December 2026" */
export const monthAndYear = (period: string) =>
  localDate(period).toLocaleDateString("en-CA", { year: "numeric", month: "long" });

export const money = (cents: number, currency: string) =>
  new Intl.NumberFormat("en-CA", { style: "currency", currency }).format(cents / 100);
