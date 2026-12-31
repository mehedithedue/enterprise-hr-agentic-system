import { useState } from "react";

import { Button } from "../../components/Button";

export function TemporaryPassword({ name, password }: { name: string; password: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(password);
    setCopied(true);
  }

  return (
    <div role="status">
      <p className="text-sm font-medium">Temporary password for {name}</p>
      <p className="mt-2 rounded-lg bg-raised px-3 py-3 font-mono text-base break-all select-all">
        {password}
      </p>
      <Button look="secondary" className="mt-3 w-full" onClick={copy}>
        {copied ? "Copied" : "Copy password"}
      </Button>
      <p className="mt-3 text-sm text-ink-secondary">
        You won't see it again after closing this. They choose their own password when they sign in.
      </p>
    </div>
  );
}
