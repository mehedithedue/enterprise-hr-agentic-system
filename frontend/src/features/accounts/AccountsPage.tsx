import { Plus } from "lucide-react";
import { useState } from "react";

import { useAccounts } from "../../api/queries";
import type { Account } from "../../api/types";
import { Button } from "../../components/Button";
import { LoadError, Loading } from "../../components/Messages";
import { roleName } from "../../components/roles";
import { AccountPanel } from "./AccountPanel";
import { NewAccountPanel } from "./NewAccountPanel";

function statusOf(account: Account): string {
  if (!account.active) return "Off";
  return account.must_change_password ? "Temporary password" : "On";
}

function AccountRow({
  account,
  selected,
  onSelect,
}: {
  account: Account;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <tr
      className={`relative border-b border-line transition-colors duration-150 last:border-0 ${
        selected ? "bg-raised" : "hover:bg-page"
      } ${account.active ? "" : "text-ink-muted"}`}
    >
      <td className="px-5 py-3">
        {/* The button covers the row, so a click anywhere opens it. */}
        <button
          type="button"
          aria-pressed={selected}
          aria-label={account.name}
          onClick={onSelect}
          className="rounded-sm text-left font-medium after:absolute after:inset-0"
        >
          {account.name}
        </button>
        <p className="truncate text-sm text-ink-muted">{account.email}</p>
      </td>
      <td className="px-5 py-3 text-sm">{roleName(account.role)}</td>
      <td className="hidden px-5 py-3 text-sm sm:table-cell">{statusOf(account)}</td>
    </tr>
  );
}

export function AccountsPage() {
  const { data, error, refetch } = useAccounts();
  const [open, setOpen] = useState<string | null>(null); // An account's ID, or "new"
  const selected = data?.items.find((account) => account.id === open);
  const close = () => setOpen(null);

  return (
    <>
      <title>Accounts | HR Assistant</title>
      <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-medium">Accounts</h1>
          <p className="mt-2 text-ink-secondary">Who can sign in, and what their role lets them do</p>
        </div>
        {data && (
          <Button onClick={() => setOpen("new")}>
            <Plus size={16} strokeWidth={1.5} aria-hidden />
            Add account
          </Button>
        )}
      </div>

      {data ? (
        <div className="flex flex-col gap-6 xl:flex-row xl:items-start">
          <div className="min-w-0 flex-1 overflow-hidden rounded-xl bg-card shadow-card">
            <table className="w-full text-left">
              <thead className="border-b border-line text-sm text-ink-muted">
                <tr>
                  <th className="px-5 py-3 font-normal">Person</th>
                  <th className="px-5 py-3 font-normal">Role</th>
                  <th className="hidden px-5 py-3 font-normal sm:table-cell">Sign-in</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((account) => (
                  <AccountRow
                    key={account.id}
                    account={account}
                    selected={account.id === open}
                    onSelect={() => setOpen(account.id)}
                  />
                ))}
              </tbody>
            </table>
          </div>
          {/* The key starts each person with a fresh panel, so nothing carries over. */}
          {selected && <AccountPanel key={selected.id} account={selected} onClose={close} />}
          {open === "new" && <NewAccountPanel onClose={close} />}
        </div>
      ) : error ? (
        <LoadError error={error} onRetry={refetch} />
      ) : (
        <Loading what="accounts" />
      )}
    </>
  );
}
