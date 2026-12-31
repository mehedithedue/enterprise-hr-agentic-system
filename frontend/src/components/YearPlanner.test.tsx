import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { YearPlanner } from "./YearPlanner";

test.each([
  [2027, 365],
  [2028, 366],
])("%i has %i days", (year, days) => {
  const { container } = render(<YearPlanner today={new Date(year, 0, 5)} />);

  expect(container.querySelectorAll("[data-day]")).toHaveLength(days);
});

test("each date sits under its own weekday", () => {
  const { container } = render(<YearPlanner today={new Date(2027, 0, 5)} />);
  const x = (day: string) =>
    Number(container.querySelector(`[data-day="${day}"]`)?.getAttribute("x"));
  const oneDay = x("2027-02-02") - x("2027-02-01");
  const daysApart = (a: string, b: string) => Math.abs(x(a) - x(b)) / oneDay;

  // 1 February, 1 March and 4 January are all Mondays. The last is in the second week of its row.
  expect(daysApart("2027-03-01", "2027-02-01")).toBe(0);
  expect(daysApart("2027-01-04", "2027-02-01")).toBe(7);
  expect(daysApart("2027-01-05", "2027-02-01")).toBe(8);
});

test("the picture is described in words", () => {
  render(<YearPlanner today={new Date(2027, 0, 5)} />);

  expect(screen.getByRole("img", { name: /2027.*approved.*waiting for a decision/i })).toBeVisible();
});
