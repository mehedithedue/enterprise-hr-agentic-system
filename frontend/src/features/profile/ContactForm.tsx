import { type FormEvent, useState } from "react";

import { asApiError } from "../../api/client";
import { useUpdateContact } from "../../api/queries";
import type { Profile } from "../../api/types";
import { Button } from "../../components/Button";
import { TextField } from "../../components/Field";
import { FormError } from "../../components/Messages";

export function ContactForm({
  profile,
  onCancel,
  onSaved,
}: {
  profile: Profile;
  onCancel: () => void;
  onSaved: () => void;
}) {
  const update = useUpdateContact();
  const [phone, setPhone] = useState(profile.phone ?? "");
  const [address, setAddress] = useState(profile.address ?? "");
  const mistakes = update.error ? asApiError(update.error).fields : {};

  function submit(event: FormEvent) {
    event.preventDefault();
    update.mutate({ phone, address }, { onSuccess: onSaved });
  }

  return (
    <form onSubmit={submit} className="mt-6 space-y-5">
      <TextField
        label="Phone"
        type="tel"
        autoComplete="tel"
        autoFocus
        required
        value={phone}
        error={mistakes.phone}
        onChange={(event) => setPhone(event.target.value)}
      />
      <TextField
        label="Address"
        autoComplete="street-address"
        required
        value={address}
        error={mistakes.address}
        onChange={(event) => setAddress(event.target.value)}
      />
      <FormError error={update.error} />
      <div className="flex gap-2">
        <Button type="submit" disabled={update.isPending}>
          Save
        </Button>
        <Button look="secondary" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
