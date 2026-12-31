import { useId } from "react";

import type { LeaveBalance, LeaveType } from "../../api/types";
import { dayAndMonth } from "../../components/format";

const NAMES: Record<LeaveType, string> = {
  annual: "Annual leave",
  sick: "Sick leave",
  unpaid: "Unpaid leave",
};

const days = (count: number) => `${count} ${count === 1 ? "day" : "days"}`;

/** One square per day, drawn like the wall planner: used, then waiting, then left. */
function DayStrip({ balance }: { balance: LeaveBalance }) {
  const squares = [
    { count: balance.used_days, look: "border-approved bg-approved/20" },
    { count: balance.reserved_days, look: "border-dashed border-pending bg-pending/10" },
    { count: balance.remaining_days, look: "border-ink/15" },
  ];
  return (
    <div aria-hidden="true" className="mt-5 flex flex-wrap gap-1">
      {squares.flatMap(({ count, look }) =>
        Array.from({ length: count }, (_, day) => (
          <span key={`${look}-${day}`} className={`h-6 w-4 rounded-sm border ${look}`} />
        )),
      )}
    </div>
  );
}

function Line({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex justify-between gap-4 border-t border-line py-2">
      <dt className="text-ink-secondary">{label}</dt>
      <dd className="tabular-nums">{value}</dd>
    </div>
  );
}

export function BalanceCard({ balance }: { balance: LeaveBalance }) {
  const id = useId();
  return (
    <section aria-labelledby={id} className="rounded-xl bg-card p-6 shadow-card">
      <h2 id={id} className="text-sm text-ink-secondary">
        {NAMES[balance.leave_type]}
      </h2>
      <p className="mt-1 text-3xl font-medium tabular-nums">{days(balance.remaining_days)} left</p>
      <DayStrip balance={balance} />
      <dl className="mt-6 text-sm">
        <Line label="Allowance" value={balance.allowance_days} />
        {balance.carried_expire_on && (
          <Line
            label={`Carried from last year, use by ${dayAndMonth(balance.carried_expire_on)}`}
            value={balance.carried_days}
          />
        )}
        <Line label="Used" value={balance.used_days} />
        <Line label="Waiting for a decision" value={balance.reserved_days} />
      </dl>
    </section>
  );
}
