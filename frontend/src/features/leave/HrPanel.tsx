import { type FormEvent, useState } from "react";

import { asApiError } from "../../api/client";
import { useApprovers, useAssignApprover, useOverride } from "../../api/queries";
import type { LeaveRequest } from "../../api/types";
import { Button } from "../../components/Button";
import { SelectField, TextField } from "../../components/Field";
import { FormError } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { RequestDetails } from "./RequestDetails";
import { decidedMessage, STATUS_COLOURS, statusOf, summaryOf } from "./words";

interface Step {
  request: LeaveRequest;
  onDone: (message: string) => void;
}

function ChooseApprover({ request, onDone }: Step) {
  const people = useApprovers(request.id);
  const assign = useAssignApprover(request.id);
  const [chosen, setChosen] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    assign.mutate(
      { approver_id: chosen },
      {
        onSuccess: ({ approver, requester }) =>
          onDone(`${approver?.name} now decides ${requester.name}'s leave.`),
      },
    );
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <SelectField
        label="Who decides"
        required
        value={chosen}
        error={assign.error ? asApiError(assign.error).fields.approver_id : undefined}
        onChange={(event) => setChosen(event.target.value)}
      >
        <option value="">Choose a person</option>
        {people.data?.items.map((person) => (
          <option key={person.id} value={person.id}>
            {person.name}
          </option>
        ))}
      </SelectField>
      <FormError error={people.error ?? assign.error} />
      <Button type="submit" className="w-full" disabled={!chosen || assign.isPending}>
        Assign
      </Button>
    </form>
  );
}

function Override({ request, onDone }: Step) {
  const override = useOverride(request.id);
  const [reason, setReason] = useState("");
  const answer = (decision: "approved" | "rejected") =>
    override.mutate(
      { decision, reason },
      { onSuccess: (saved) => onDone(decidedMessage(saved)) },
    );

  return (
    <div className="space-y-4">
      <TextField
        label="Reason"
        hint={`${request.requester.name} sees this, and it stays in the audit history.`}
        maxLength={500}
        value={reason}
        error={override.error ? asApiError(override.error).fields.reason : undefined}
        onChange={(event) => setReason(event.target.value)}
      />
      <FormError error={override.error} />
      <div className="flex gap-2">
        {request.actions.includes("override_approve") && (
          <Button
            className="flex-1"
            disabled={override.isPending}
            onClick={() => answer("approved")}
          >
            Approve
          </Button>
        )}
        {request.actions.includes("override_reject") && (
          <Button
            look="secondary"
            className="flex-1"
            disabled={override.isPending}
            onClick={() => answer("rejected")}
          >
            Reject
          </Button>
        )}
      </div>
    </div>
  );
}

export function HrPanel({ request, onDone, onClose }: Step & { onClose: () => void }) {
  const assigns = request.actions.includes("assign_approver");
  const overrides =
    request.actions.includes("override_approve") || request.actions.includes("override_reject");

  return (
    <Panel title={request.requester.name} subtitle={summaryOf(request)} onClose={onClose}>
      <div className="space-y-5">
        <RequestDetails request={request} />
        <p className={`text-sm ${STATUS_COLOURS[request.status]}`}>{statusOf(request)}</p>
        {request.decision?.comment && (
          <p className="text-sm break-words text-ink-secondary">
            {request.decision.decided_by.name} wrote: {request.decision.comment}
          </p>
        )}
        {assigns && <ChooseApprover request={request} onDone={onDone} />}
        {overrides && <Override request={request} onDone={onDone} />}
        {!assigns && !overrides && (
          <p className="text-sm text-ink-muted">Nothing can be changed here.</p>
        )}
      </div>
    </Panel>
  );
}
