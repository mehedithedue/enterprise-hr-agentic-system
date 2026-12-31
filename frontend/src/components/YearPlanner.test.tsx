import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { approvedLeave, saraBalance, waitingLeave } from "../test/fakeServer";
import { YearPlanner } from "./YearPlanner";

const empty = { requests: [], holidays: [], today: "2027-01-05" };

test.each([
  [2027, 365],
  [2028, 366],
])("%i has %i days", (year, days) => {
  const { container } = render(<YearPlanner {...empty} year={year} />);

  expect(container.querySelectorAll("[data-day]")).toHaveLength(days);
});

test("each date sits under its own weekday", () => {
  const { container } = render(<YearPlanner {...empty} year={2027} />);
  const x = (day: string) =>
    Number(container.querySelector(`[data-day="${day}"]`)?.getAttribute("x"));
  const oneDay = x("2027-02-02") - x("2027-02-01");
  const daysApart = (a: string, b: string) => Math.abs(x(a) - x(b)) / oneDay;

  // 1 February, 1 March and 4 January are all Mondays. The last is in the second week of its row.
  expect(daysApart("2027-03-01", "2027-02-01")).toBe(0);
  expect(daysApart("2027-01-04", "2027-02-01")).toBe(7);
  expect(daysApart("2027-01-05", "2027-02-01")).toBe(8);
});

test("leave covers only its working days, and unsuccessful leave isn't drawn", () => {
  const rejected = { ...approvedLeave, id: "rejected", status: "rejected" as const };
  const { container } = render(
    <YearPlanner
      {...empty}
      year={2027}
      requests={[approvedLeave, waitingLeave, rejected]}
      holidays={saraBalance.holidays}
    />,
  );
  const bands = [...container.querySelectorAll("[data-band]")].map((b) => b.getAttribute("data-band"));

  // The waiting leave is a Thursday, then Good Friday and a weekend, then a Monday.
  expect(bands).toEqual([
    "approved 2027-02-01 4",
    "waiting 2027-03-25 1",
    "waiting 2027-03-29 1",
  ]);
});

test("the picture is described in words", () => {
  render(<YearPlanner {...empty} year={2027} requests={[approvedLeave, waitingLeave]} />);

  expect(
    screen.getByRole("img", {
      name: "Wall planner for 2027. Approved: February 1 to February 4. Waiting for a decision: March 25 to March 29.",
    }),
  ).toBeVisible();
});

test("a year without leave says so", () => {
  render(<YearPlanner {...empty} year={2027} />);

  expect(screen.getByRole("img", { name: "Wall planner for 2027. No leave yet." })).toBeVisible();
});
