import { type FormEvent, useState } from "react";

import { asApiError } from "../../api/client";
import { useCandidates, useCreateAccount } from "../../api/queries";
import type { Role } from "../../api/types";
import { Button } from "../../components/Button";
import { SelectField, TextField } from "../../components/Field";
import { FormError, LoadError, Loading } from "../../components/Messages";
import { Panel } from "../../components/Panel";
import { RoleChoice } from "./RoleChoice";
import { TemporaryPassword } from "./TemporaryPassword";

function NewAccountForm() {
  const candidates = useCandidates();
  const create = useCreateAccount();
  const [employeeId, setEmployeeId] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<Role>("employee");
  const mistakes = create.error ? asApiError(create.error).fields : {};

  if (create.data) {
    return (
      <TemporaryPassword
        name={create.data.account.name}
        password={create.data.temporary_password}
      />
    );
  }
  if (candidates.error) {
    return <LoadError error={candidates.error} onRetry={candidates.refetch} />;
  }
  if (!candidates.data) return <Loading what="employees" />;
  if (candidates.data.items.length === 0) {
    return <p className="text-sm text-ink-secondary">Every employee already has an account.</p>;
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate({ employee_id: employeeId, email, role });
  }

  return (
    <form onSubmit={submit} className="space-y-5">
      <SelectField
        label="Employee"
        required
        value={employeeId}
        error={mistakes.employee_id}
        onChange={(event) => setEmployeeId(event.target.value)}
      >
        <option value="" disabled>
          Choose a person
        </option>
        {candidates.data.items.map((person) => (
          <option key={person.id} value={person.id}>
            {person.name}
          </option>
        ))}
      </SelectField>
      <TextField
        label="Work email"
        type="email"
        autoComplete="off"
        required
        value={email}
        error={mistakes.email}
        onChange={(event) => setEmail(event.target.value)}
      />
      <RoleChoice value={role} onChange={setRole} />
      <FormError error={create.error} />
      <Button type="submit" className="w-full" disabled={create.isPending}>
        Create account
      </Button>
    </form>
  );
}

export function NewAccountPanel({ onClose }: { onClose: () => void }) {
  return (
    <Panel title="New account" onClose={onClose}>
      <NewAccountForm />
    </Panel>
  );
}
