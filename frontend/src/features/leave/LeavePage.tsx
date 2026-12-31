import { useState } from "react";

import { useLeaveBalance } from "../../api/queries";
import { LoadError, Loading } from "../../components/Messages";
import { BalanceCard } from "./BalanceCard";

function Years({
  years,
  selected,
  onSelect,
}: {
  years: number[];
  selected: number;
  onSelect: (year: number) => void;
}) {
  return (
    <div role="group" aria-label="Year" className="flex gap-1 rounded-lg bg-raised p-1">
      {years.map((year) => (
        <button
          key={year}
          type="button"
          aria-pressed={year === selected}
          onClick={() => onSelect(year)}
          className={`h-7 rounded-md px-3 text-sm tabular-nums transition-colors duration-150 ${
            year === selected
              ? "bg-card font-medium shadow-hairline"
              : "text-ink-secondary hover:text-ink"
          }`}
        >
          {year}
        </button>
      ))}
    </div>
  );
}

function Balances({ year }: { year?: number }) {
  const { data, error, refetch } = useLeaveBalance(year);

  if (!data) {
    return error ? (
      <LoadError error={error} onRetry={refetch} />
    ) : (
      <Loading what="your leave balance" />
    );
  }
  if (data.balances.length === 0) {
    return <p className="text-ink-secondary">There is no leave balance for {data.year} yet.</p>;
  }
  return (
    <div className="grid items-start gap-6 md:grid-cols-2">
      {data.balances.map((balance) => (
        <BalanceCard key={balance.leave_type} balance={balance} />
      ))}
    </div>
  );
}

export function LeavePage() {
  const thisYear = useLeaveBalance().data?.year; // The server's year, not this computer's
  const [chosen, setChosen] = useState<number>();

  return (
    <>
      <title>My leave | HR Assistant</title>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <h1 className="text-3xl font-medium">My leave</h1>
        {thisYear && (
          <Years
            years={[thisYear, thisYear + 1]}
            selected={chosen ?? thisYear}
            onSelect={(year) => setChosen(year === thisYear ? undefined : year)}
          />
        )}
      </div>
      <Balances year={chosen} />
    </>
  );
}
