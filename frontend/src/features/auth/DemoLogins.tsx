import type { Role } from "../../api/types";
import { roleName } from "../../components/roles";

// The same made-up accounts as backend/app/seeders/demo_logins.py. A backend test compares them.
const DEMO_PASSWORD = "hr-demo-2026";
const DEMO_LOGINS: { email: string; role: Role }[] = [
  { email: "sara@example.com", role: "employee" },
  { email: "omar@example.com", role: "employee" },
  { email: "maya@example.com", role: "manager" },
  { email: "hana@example.com", role: "hr_admin" },
  { email: "alex@example.com", role: "system_admin" },
];

export function DemoLogins({ onChoose }: { onChoose: (email: string, password: string) => void }) {
  return (
    <section aria-labelledby="demo-logins" className="mt-6 px-6 sm:px-8">
      <h2 id="demo-logins" className="text-sm font-medium">
        Demo logins
      </h2>
      <p className="mt-1 text-sm text-ink-secondary">
        Choose one to fill in the form.
        <br />
        Password: <span className="font-mono whitespace-nowrap text-ink">{DEMO_PASSWORD}</span>
      </p>
      <ul className="-mx-2 mt-2">
        {DEMO_LOGINS.map(({ email, role }) => (
          <li key={email}>
            <button
              type="button"
              onClick={() => onChoose(email, DEMO_PASSWORD)}
              className="flex min-h-8 w-full items-center justify-between gap-4 rounded-md px-2 text-left text-sm transition-colors duration-150 hover:bg-raised"
            >
              <span>{email}</span>
              <span className="text-ink-muted">{roleName(role)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
