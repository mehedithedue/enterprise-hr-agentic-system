import { type FormEvent, useState } from "react";

import { asApiError } from "../../api/client";
import { useLeaveCheck, useRequestLeave } from "../../api/queries";
import type { LeaveRequest, LeaveType } from "../../api/types";
import { Button } from "../../components/Button";
import { SelectField, TextField } from "../../components/Field";
import { FormError } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { days, LEAVE_NAMES } from "./words";

/** While a year is being typed, the browser already offers dates such as 0002-05-03. */
const isComplete = (date: string) => date >= "2000";

export function RequestForm({
  onClose,
  onSent,
}: {
  onClose: () => void;
  onSent: (request: LeaveRequest) => void;
}) {
  const [leaveType, setLeaveType] = useState<LeaveType>("annual");
  const [firstDay, setFirstDay] = useState("");
  const [lastDay, setLastDay] = useState("");
  const [note, setNote] = useState("");
  const send = useRequestLeave();

  const dates = { leave_type: leaveType, start_date: firstDay, end_date: lastDay };
  const check = useLeaveCheck(isComplete(firstDay) && isComplete(lastDay) ? dates : null);
  const problems = check.data?.problems ?? [];
  const mistakes = check.error ? asApiError(check.error).fields : {};
  const refused = problems.length > 0 || Object.keys(mistakes).length > 0;

  function submit(event: FormEvent) {
    event.preventDefault();
    send.mutate({ ...dates, note: note || null }, { onSuccess: onSent });
  }

  return (
    <Panel title="Request leave" onClose={onClose}>
      <form onSubmit={submit} className="space-y-5">
        <SelectField
          label="Type"
          value={leaveType}
          onChange={(event) => setLeaveType(event.target.value as LeaveType)}
        >
          {Object.entries(LEAVE_NAMES).map(([type, name]) => (
            <option key={type} value={type}>
              {name}
            </option>
          ))}
        </SelectField>
        <TextField
          label="First day"
          type="date"
          required
          value={firstDay}
          error={mistakes.start_date}
          onChange={(event) => setFirstDay(event.target.value)}
        />
        <TextField
          label="Last day"
          type="date"
          required
          value={lastDay}
          error={mistakes.end_date}
          onChange={(event) => setLastDay(event.target.value)}
        />
        <div role="status" className="space-y-2 text-sm empty:hidden">
          {check.data && (
            <p className="font-medium">{days(check.data.working_days, "working")}</p>
          )}
          {problems.map((problem) => (
            <p key={problem.code} className="text-rejected">
              {problem.message}
            </p>
          ))}
        </div>
        <TextField
          label="Note (optional)"
          hint="The person who decides, your manager and HR can read this."
          maxLength={500}
          value={note}
          onChange={(event) => setNote(event.target.value)}
        />
        <FormError error={send.error} />
        <Button type="submit" className="w-full" disabled={refused || send.isPending}>
          Send request
        </Button>
      </form>
    </Panel>
  );
}
