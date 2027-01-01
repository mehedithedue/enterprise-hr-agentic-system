/** Built from its parts: `new Date("2027-03-31")` is midnight UTC, still the 30th in Toronto. */
export function localDate(isoDate: string): Date {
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

/** "March 31", or "March 31 to April 2" */
export const dayRange = (first: string, last: string) =>
  first === last ? dayAndMonth(first) : `${dayAndMonth(first)} to ${dayAndMonth(last)}`;

/** The company's calendar day, `2027-01-12`, at this moment. Works wherever the computer is. */
export const companyDay = (moment: string | Date) =>
  new Date(moment).toLocaleDateString("en-CA", { timeZone: "America/Toronto" });

/** The moment as "Jan 12, 2027, 9:05 p.m.", in the company's time zone */
export const dateAndTime = (moment: string) =>
  new Date(moment).toLocaleString("en-CA", {
    timeZone: "America/Toronto",
    dateStyle: "medium",
    timeStyle: "short",
  });

export const isoDay = (date: Date) =>
  [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map((part) => String(part).padStart(2, "0"))
    .join("-");
