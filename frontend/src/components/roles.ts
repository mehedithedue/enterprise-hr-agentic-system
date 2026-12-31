import type { Role } from "../api/types";

export const ROLES: { role: Role; name: string; adds: string }[] = [
  { role: "employee", name: "Employee", adds: "Own records only" },
  { role: "manager", name: "Manager", adds: "Their direct reports, and leave assigned to them" },
  {
    role: "hr_admin",
    name: "HR administrator",
    adds: "Everyone's HR records except payroll, and policies",
  },
  { role: "system_admin", name: "System administrator", adds: "Accounts, with no HR access" },
];

export function roleName(role: Role): string {
  return ROLES.find((known) => known.role === role)?.name ?? role;
}
