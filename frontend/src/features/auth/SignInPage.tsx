import { type FormEvent, useState } from "react";

import { useSignIn } from "../../api/queries";
import { Button } from "../../components/Button";
import { PasswordField, TextField } from "../../components/Field";
import { Logo } from "../../components/Logo";
import { FormError } from "../../components/Messages";
import { DemoLogins } from "./DemoLogins";

export function SignInPage() {
  const signIn = useSignIn();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  function submit(event: FormEvent) {
    event.preventDefault();
    signIn.mutate({ email, password });
  }

  return (
    <main className="grid min-h-dvh place-items-center px-4 py-12">
      <title>Sign in | HR Assistant</title>
      <div className="w-full max-w-[400px]">
        <div className="mb-6 flex justify-center">
          <Logo />
        </div>
        <div className="rounded-2xl bg-card p-6 shadow-card sm:p-8">
          <h1 className="text-xl font-medium">Sign in</h1>
          <p className="mt-1 text-sm text-ink-secondary">
            Use the work email and password your company gave you.
          </p>
          <form onSubmit={submit} className="mt-6 space-y-5">
            <TextField
              label="Work email"
              type="email"
              name="email"
              autoComplete="username"
              required
              autoFocus
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
            <PasswordField
              label="Password"
              name="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <FormError error={signIn.error} />
            <Button type="submit" size="large" className="w-full" disabled={signIn.isPending}>
              {signIn.isPending ? "Signing in" : "Sign in"}
            </Button>
          </form>
        </div>
        <p className="mt-6 text-center text-sm text-ink-muted">
          No account, or forgot your password?
          <br />
          Ask your system administrator.
        </p>
        {/* Only while developing: a published app must not show anyone a password. */}
        {import.meta.env.DEV && (
          <DemoLogins
            onChoose={(demoEmail, demoPassword) => {
              setEmail(demoEmail);
              setPassword(demoPassword);
            }}
          />
        )}
      </div>
    </main>
  );
}
