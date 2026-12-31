import { type FormEvent, useState } from "react";

import { asApiError } from "../../api/client";
import { useChangePassword, useSignOut } from "../../api/queries";
import { Button } from "../../components/Button";
import { PasswordField } from "../../components/Field";
import { Logo } from "../../components/Logo";
import { FormError } from "../../components/Messages";

function PasswordForm({ currentLabel }: { currentLabel: string }) {
  const change = useChangePassword();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const mistakes = change.error ? asApiError(change.error).fields : {};

  function submit(event: FormEvent) {
    event.preventDefault();
    change.mutate(
      { current_password: current, new_password: next },
      {
        onSuccess: () => {
          setCurrent("");
          setNext("");
        },
      },
    );
  }

  return (
    <form onSubmit={submit} className="mt-8 max-w-sm space-y-5">
      <PasswordField
        label={currentLabel}
        autoComplete="current-password"
        required
        value={current}
        error={mistakes.current_password}
        onChange={(event) => setCurrent(event.target.value)}
      />
      <PasswordField
        label="New password"
        hint="At least 12 characters. A few unrelated words work well."
        autoComplete="new-password"
        required
        value={next}
        error={mistakes.new_password}
        onChange={(event) => setNext(event.target.value)}
      />
      <FormError error={change.error} />
      <Button type="submit" size="large" disabled={change.isPending}>
        Save password
      </Button>
      <p role="status" className="text-sm text-ink-secondary">
        {change.isSuccess && "Password changed. Your other devices are signed out."}
      </p>
    </form>
  );
}

export function ChangePasswordPage() {
  return (
    <>
      <title>Change password | HR Assistant</title>
      <h1 className="text-3xl font-medium">Change password</h1>
      <PasswordForm currentLabel="Current password" />
    </>
  );
}

/** Shown instead of the whole app while someone still has a temporary password. */
export function FirstPasswordPage({ name }: { name: string }) {
  const signOut = useSignOut();
  return (
    <main className="mx-auto min-h-dvh max-w-md px-6 py-12">
      <title>Choose your password | HR Assistant</title>
      <Logo />
      <h1 className="mt-16 text-3xl font-medium">Choose your own password</h1>
      <p className="mt-2 text-ink-secondary">
        {name}, the password you were given is temporary. Pick one that only you know.
      </p>
      <PasswordForm currentLabel="Temporary password" />
      <Button look="quiet" className="mt-4 -ml-4" onClick={() => signOut.mutate()}>
        Sign out
      </Button>
    </main>
  );
}
