import { useState } from "react";

import { useChangeAccount, useResetPassword } from "../../api/queries";
import type { Account } from "../../api/types";
import { Button } from "../../components/Button";
import { FormError } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { roleName } from "../../components/roles";
import { RoleChoice } from "./RoleChoice";
import { TemporaryPassword } from "./TemporaryPassword";

/** A button that says what will happen and asks once more. */
function AskFirst({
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
    <div className="rounded-lg bg-raised p-3">
      <p className="text-sm">{warning}</p>
      <div className="mt-3 flex gap-2">
        <Button
          disabled={busy}
          onClick={() => {
            onYes();
            setAsking(false);
          }}
        >
          {yes}
        </Button>
        {/* Focus starts here, so pressing Enter twice by accident changes nothing. */}
        <Button look="quiet" autoFocus onClick={() => setAsking(false)}>
          Cancel
        </Button>
      </div>
    </div>
  );
}

function OtherPersonsAccount({ account }: { account: Account }) {
  const change = useChangeAccount(account.id);
  const reset = useResetPassword(account.id);
  const [role, setRole] = useState(account.role);
  const [done, setDone] = useState("");
  const firstName = account.name.split(" ")[0];

  if (reset.data) {
    return <TemporaryPassword name={account.name} password={reset.data.temporary_password} />;
  }

  return (
    <div className="space-y-6">
      <div>
        <RoleChoice
          value={role}
          onChange={(next) => {
            setRole(next);
            setDone("");
          }}
        />
        {role !== account.role && (
          <Button
            className="mt-3 w-full"
            disabled={change.isPending}
            onClick={() =>
              change.mutate(
                { role },
                {
                  onSuccess: (saved) => {
                    const name = roleName(saved.role);
                    const text = name.startsWith("HR") ? `an ${name}` : `a ${name.toLowerCase()}`;
                    setDone(`${account.name} is now ${text}`);
                  },
                },
              )
            }
          >
            Save role
          </Button>
        )}
        <p role="status" className="mt-2 text-sm text-ink-secondary empty:hidden">
          {done}
        </p>
      </div>

      <FormError error={change.error ?? reset.error} />

      <div className="space-y-2 border-t border-line pt-5">
        <AskFirst
          action="Reset password"
          warning={`${firstName}'s current password stops working, and they are signed out everywhere.`}
          yes="Yes, reset it"
          busy={reset.isPending}
          onYes={() => reset.mutate()}
        />
        {account.active ? (
          <AskFirst
            action="Turn off account"
            warning={`${firstName} is signed out and can't sign in until you turn the account on again. Their records stay.`}
            yes="Yes, turn it off"
            busy={change.isPending}
            onYes={() => change.mutate({ active: false })}
          />
        ) : (
          <Button
            look="secondary"
            className="w-full"
            disabled={change.isPending}
            onClick={() => change.mutate({ active: true })}
          >
            Turn on account
          </Button>
        )}
      </div>
    </div>
  );
}

export function AccountPanel({ account, onClose }: { account: Account; onClose: () => void }) {
  return (
    <Panel title={account.name} subtitle={account.job_title} onClose={onClose}>
      {account.can_change ? (
        <OtherPersonsAccount account={account} />
      ) : (
        <p className="text-sm text-ink-secondary">
          You can't change your own account here, so nobody can give themselves more access. Another
          system administrator can do it.
        </p>
      )}
    </Panel>
  );
}
