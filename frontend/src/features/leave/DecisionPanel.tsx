import { useState } from "react";

import { useDecide } from "../../api/queries";
import type { LeaveRequest } from "../../api/types";
import { Button } from "../../components/Button";
import { TextField } from "../../components/Field";
import { FormError } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { RequestDetails } from "./RequestDetails";
import { summaryOf } from "./words";

export function DecisionPanel({
  request,
  onClose,
  onDecided,
}: {
  request: LeaveRequest;
  onClose: () => void;
  onDecided: (request: LeaveRequest) => void;
}) {
  const [comment, setComment] = useState("");
  const decide = useDecide(request.id);
  const answer = (decision: "approved" | "rejected") =>
    decide.mutate({ decision, comment: comment || null }, { onSuccess: onDecided });

  return (
    <Panel title={request.requester.name} subtitle={summaryOf(request)} onClose={onClose}>
      <div className="space-y-5">
        <RequestDetails request={request} />
        <TextField
          label="Comment (optional)"
          hint={`${request.requester.name} sees this with your decision.`}
          maxLength={500}
          value={comment}
          onChange={(event) => setComment(event.target.value)}
        />
        <FormError error={decide.error} />
        <div className="flex gap-2">
          <Button className="flex-1" disabled={decide.isPending} onClick={() => answer("approved")}>
            Approve
          </Button>
          <Button
            look="secondary"
            className="flex-1"
            disabled={decide.isPending}
            onClick={() => answer("rejected")}
          >
            Reject
          </Button>
        </div>
      </div>
    </Panel>
  );
}
