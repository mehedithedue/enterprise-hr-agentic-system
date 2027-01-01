import { Plus } from "lucide-react";
import { type ReactNode, useState } from "react";

import { useLeaveBalance, useMyLeaveRequests } from "../../api/queries";
import type { LeaveRequest } from "../../api/types";
import { Button } from "../../components/Button";
import { companyDay } from "../../components/format";
import { LoadError, Loading } from "../../components/Messages";
import { YearPlanner } from "../../components/YearPlanner";
import { BalanceCard } from "./BalanceCard";
import { RequestForm } from "./RequestForm";
import { RequestList } from "./RequestList";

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

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-10">
      <h2 className="mb-4 text-xl font-medium">{title}</h2>
      {children}
    </section>
  );
}

const yearOf = (request: LeaveRequest) => Number(request.start_date.slice(0, 4));

/** Only says what was saved: who decides comes from the server's answer. */
const sentMessage = ({ approver }: LeaveRequest) =>
  approver
    ? `Sent to ${approver.name}. You'll see the decision here.`
    : "Sent. HR will choose who decides, and you'll see the decision here.";

function Year({
  year,
  onChange,
}: {
  year?: number;
  onChange: (request: LeaveRequest) => void;
}) {
  const balance = useLeaveBalance(year);
  const requests = useMyLeaveRequests();
  const error = balance.error ?? requests.error;

  if (!balance.data || !requests.data) {
    if (!error) return <Loading what="your leave" />;
    const retry = () => {
      if (balance.error) balance.refetch();
      if (requests.error) requests.refetch();
    };
    return <LoadError error={error} onRetry={retry} />;
  }

  const { year: shown, balances, holidays } = balance.data;
  const inYear = requests.data.items.filter((request) => yearOf(request) === shown);
  return (
    <>
      {balances.length > 0 ? (
        <div className="grid items-start gap-6 md:grid-cols-2">
          {balances.map((item) => (
            <BalanceCard key={item.leave_type} balance={item} />
          ))}
        </div>
      ) : (
        <p className="text-ink-secondary">There is no leave balance for {shown} yet.</p>
      )}
      <Section title="Your requests">
        <RequestList year={shown} requests={inYear} onChange={onChange} />
      </Section>
      <Section title="Year planner">
        {/* On a phone the planner scrolls by itself, because its days would be too small to read. */}
        <div
          role="group"
          aria-label="Year planner"
          tabIndex={0}
          className="overflow-x-auto rounded-xl shadow-card"
        >
          <YearPlanner
            year={shown}
            today={companyDay(new Date())}
            requests={inYear}
            holidays={holidays}
            className="w-full min-w-[720px]"
          />
        </div>
      </Section>
    </>
  );
}

export function LeavePage() {
  const thisYear = useLeaveBalance().data?.year; // The server's year, not this computer's
  const requests = useMyLeaveRequests().data?.items ?? [];
  const [chosen, setChosen] = useState<number>();
  // The open form: a new request, or other dates for an earlier one
  const [form, setForm] = useState<"new" | LeaveRequest>();
  const [sent, setSent] = useState<LeaveRequest>();

  const openForm = (next: "new" | LeaveRequest) => {
    setSent(undefined);
    setForm(next);
  };
  const showYear = (year: number) => setChosen(year === thisYear ? undefined : year);
  const years = thisYear
    ? [...new Set([thisYear, thisYear + 1, ...requests.map(yearOf)])].sort()
    : [];

  return (
    <>
      <title>My leave | HR Assistant</title>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <h1 className="text-3xl font-medium">My leave</h1>
        <div className="flex flex-wrap items-center gap-3">
          {thisYear && (
            <Years years={years} selected={chosen ?? thisYear} onSelect={showYear} />
          )}
          <Button
            onClick={() => openForm("new")}
          >
            <Plus size={16} strokeWidth={1.5} aria-hidden />
            Request leave
          </Button>
        </div>
      </div>
      <p role="status" className="mb-6 rounded-lg bg-raised px-4 py-3 text-sm empty:hidden">
        {sent && sentMessage(sent)}
      </p>
      <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
        <div className="min-w-0 flex-1">
          <Year year={chosen} onChange={openForm} />
        </div>
        {form && (
          <RequestForm
            key={form === "new" ? form : form.id}
            changing={form === "new" ? undefined : form}
            onClose={() => setForm(undefined)}
            onSent={(request) => {
              setForm(undefined);
              setSent(request);
              showYear(yearOf(request));
            }}
          />
        )}
      </div>
    </>
  );
}
