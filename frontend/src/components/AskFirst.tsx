import { useState } from "react";

import { Button } from "./Button";

/** A button that says what will happen and asks once more. */
export function AskFirst({
  action,
  warning,
  yes,
  busy,
  onYes,
}: {
  action: string;
  warning: string;
  yes: string;
  busy: boolean;
  onYes: () => void;
}) {
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return (
      <Button look="secondary" className="w-full" onClick={() => setAsking(true)}>
        {action}
      </Button>
    );
  }
  return (
    <Confirm
      warning={warning}
      yes={yes}
      busy={busy}
      onYes={() => {
        onYes();
        setAsking(false);
      }}
      onCancel={() => setAsking(false)}
    />
  );
}

/** Only the question, for a screen that has its own button. */
export function Confirm({
  warning,
  yes,
  busy,
  onYes,
  onCancel,
}: {
  warning: string;
  yes: string;
  busy: boolean;
  onYes: () => void;
  onCancel: () => void;
}) {
  return (
    <div className="rounded-lg bg-raised p-3">
      <p className="text-sm">{warning}</p>
      <div className="mt-3 flex gap-2">
        <Button disabled={busy} onClick={onYes}>
          {yes}
        </Button>
        {/* Focus starts here, so pressing Enter twice by accident changes nothing. */}
        <Button look="quiet" autoFocus onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </div>
  );
}
