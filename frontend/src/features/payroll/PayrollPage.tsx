import { asApiError } from "../../api/client";
import { useMyPayroll } from "../../api/queries";
import type { Payroll } from "../../api/types";
import { Detail } from "../../components/Detail";
import { fullDate, money, monthAndYear } from "../../components/format";
import { LoadError, Loading } from "../../components/Messages";

function Summary({ payroll }: { payroll: Payroll }) {
  return (
    <section
      aria-labelledby="payroll-period"
      className="max-w-xl rounded-xl bg-card p-6 shadow-card"
    >
      <h2 id="payroll-period" className="text-xl font-medium">
        {monthAndYear(payroll.period)}
      </h2>
      <p className="mt-6 text-sm text-ink-muted">Net pay</p>
      <p className="mt-1 text-3xl font-medium tabular-nums">
        {money(payroll.net_cents, payroll.currency)}
      </p>
      <dl className="mt-6 border-t border-line">
        <Detail label="Gross pay" value={money(payroll.gross_cents, payroll.currency)} />
        <Detail label="Deductions" value={money(payroll.deductions_cents, payroll.currency)} />
        <Detail label="Pay date" value={fullDate(payroll.pay_date)} />
        <Detail label="Bank account" value={`Ending in ${payroll.bank_account_last4}`} />
      </dl>
      <p className="mt-4 text-sm text-ink-muted">
        Only you can see this. HR and your manager can't open it here.
      </p>
    </section>
  );
}

export function PayrollPage() {
  const { data: payroll, error, refetch } = useMyPayroll();

  return (
    <>
      <title>Payroll | HR Assistant</title>
      <h1 className="mb-8 text-3xl font-medium">Payroll</h1>
      {payroll ? (
        <Summary payroll={payroll} />
      ) : !error ? (
        <Loading what="your payroll summary" />
      ) : asApiError(error).code === "not_found" ? (
        <p className="text-ink-secondary">You don't have a payroll summary yet.</p>
      ) : (
        <LoadError error={error} onRetry={refetch} />
      )}
    </>
  );
}
