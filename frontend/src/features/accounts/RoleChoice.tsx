import type { Role } from "../../api/types";
import { ROLES } from "../../components/roles";

export function RoleChoice({ value, onChange }: { value: Role; onChange: (role: Role) => void }) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium">Role</legend>
      <div className="space-y-1">
        {ROLES.map(({ role, name, adds }) => (
          <label
            key={role}
            className="flex cursor-pointer gap-3 rounded-lg px-3 py-2 transition-colors duration-150 hover:bg-page has-checked:bg-raised"
          >
            <input
              type="radio"
              name="role"
              checked={value === role}
              onChange={() => onChange(role)}
              className="mt-0.5 size-4 shrink-0 accent-accent"
            />
            <span className="text-sm">
              {name}
              <span className="block text-ink-muted">{adds}</span>
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
