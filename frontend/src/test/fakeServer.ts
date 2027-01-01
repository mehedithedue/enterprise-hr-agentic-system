import { vi } from "vitest";

import type {
  Account,
  LeaveRequest,
  Me,
  Payroll,
  Policy,
  Profile,
  Ticket,
  YearBalance,
} from "../api/types";

export interface Call {
  route: string;
  body: unknown;
  headers: Headers;
}

type Answer = { status?: number; body?: unknown; stream?: LiveAnswer } | "unreachable";
type Routes = Record<string, Answer | (() => Answer)>;

/** An answer of the assistant that the test sends part by part. */
export class LiveAnswer {
  stopped = false; // The browser closed the connection
  private controller!: ReadableStreamDefaultController<Uint8Array>;
  private readonly body = new ReadableStream<Uint8Array>({
    start: (controller) => {
      this.controller = controller;
    },
  });

  open(signal?: AbortSignal | null): Response {
    signal?.addEventListener("abort", () => {
      this.stopped = true;
      this.controller.error(signal.reason);
    });
    return new Response(this.body, { headers: { "Content-Type": "text/event-stream" } });
  }

  sendLine(line: string) {
    this.controller.enqueue(new TextEncoder().encode(`data: ${line}\n\n`));
  }

  send(...parts: object[]) {
    for (const part of parts) this.sendLine(JSON.stringify(part));
  }

  write(...pieces: string[]) {
    for (const delta of pieces) this.send({ type: "text-delta", id: "text-1", delta });
  }

  end(last: object = { type: "finish" }) {
    this.send(last);
    this.sendLine("[DONE]");
    this.controller.close();
  }

  breakOff() {
    this.controller.error(new TypeError("network error"));
  }
}

/** Answers `fetch` from a list such as `"GET /api/auth/me"`, and remembers each call. */
export function fakeServer(routes: Routes): { routes: Routes; calls: Call[] } {
  const calls: Call[] = [];

  vi.stubGlobal("fetch", async (path: string, options: RequestInit = {}) => {
    const route = `${options.method ?? "GET"} ${path}`;
    const body: unknown =
      typeof options.body === "string"
        ? JSON.parse(options.body)
        : options.body instanceof FormData
          ? Object.fromEntries(options.body)
          : undefined;
    calls.push({ route, body, headers: new Headers(options.headers) });

    const found = routes[route];
    if (!found) throw new Error(`The test has no answer for ${route}`);
    const answer = typeof found === "function" ? found() : found;
    if (answer === "unreachable") throw new TypeError("Failed to fetch");

    if (answer.stream) return answer.stream.open(options.signal);

    const status = answer.status ?? 200;
    return new Response(status === 204 ? null : JSON.stringify(answer.body), { status });
  });

  return { routes, calls };
}

export function refusal(status: number, code: string, message: string, fields?: object): Answer {
  return { status, body: { error: { code, message, fields } } };
}

export const notSignedIn = refusal(401, "not_signed_in", "Please sign in.");

export const sara: Me = {
  id: "sara",
  name: "Sara Khan",
  email: "sara@example.com",
  role: "employee",
  must_change_password: false,
  permissions: [
    "chat.use",
    "profile.read",
    "profile.update_contact",
    "leave_balance.read",
    "payroll.read",
    "ticket.create",
    "policy.read",
  ],
};

export const maya: Me = {
  id: "maya",
  name: "Maya Chen",
  email: "maya@example.com",
  role: "manager",
  must_change_password: false,
  permissions: ["chat.use", "profile.read", "leave_balance.read", "leave_request.decide"],
};

export const hana: Me = {
  id: "hana",
  name: "Hana Sato",
  email: "hana@example.com",
  role: "hr_admin",
  must_change_password: false,
  permissions: [
    "chat.use",
    "profile.read",
    "ticket.create",
    "ticket.update",
    "policy.read",
    "policy.manage",
    "policy.change_readers",
    "leave_request.decide",
    "leave_request.override",
    "audit.read",
  ],
};

export const alex: Me = {
  id: "alex",
  name: "Alex Morgan",
  email: "alex@example.com",
  role: "system_admin",
  must_change_password: false,
  permissions: [
    "chat.use",
    "profile.read",
    "account.manage",
    "policy.read",
    "policy.change_readers",
    "audit.read",
  ],
};

export const saraProfile: Profile = {
  id: "sara",
  name: "Sara Khan",
  job_title: "Software Engineer",
  department: "Engineering",
  manager_name: "Maya Chen",
  phone: "416-555-0106",
  address: "6 Example Street, Toronto",
};

export const saraAccount: Account = {
  id: "account-sara",
  employee_id: "sara",
  name: "Sara Khan",
  job_title: "Software Engineer",
  email: "sara@example.com",
  role: "employee",
  active: true,
  must_change_password: false,
  can_change: true,
};

export const alexAccount: Account = {
  ...saraAccount,
  id: "account-alex",
  employee_id: "alex",
  name: "Alex Morgan",
  job_title: "System Administrator",
  email: "alex@example.com",
  role: "system_admin",
  can_change: false,
};

export const saraBalance: YearBalance = {
  year: 2027,
  balances: [
    {
      leave_type: "annual",
      allowance_days: 20,
      carried_days: 3,
      carried_expire_on: "2027-03-31",
      used_days: 4,
      reserved_days: 2,
      remaining_days: 17,
    },
    {
      leave_type: "sick",
      allowance_days: 10,
      carried_days: 0,
      carried_expire_on: null,
      used_days: 0,
      reserved_days: 0,
      remaining_days: 10,
    },
  ],
  holidays: [{ day: "2027-03-26", name: "Good Friday" }],
};

/** Waiting for Maya, over a weekend and a holiday. */
export const waitingLeave: LeaveRequest = {
  id: "waiting",
  status: "pending_approval",
  leave_type: "annual",
  start_date: "2027-03-25",
  end_date: "2027-03-29",
  working_days: 2,
  note: null,
  requester: { id: "sara", name: "Sara Khan" },
  approver: { id: "maya", name: "Maya Chen" },
  replaces: null,
  decision: null,
  actions: [],
  submitted_at: "2027-01-04T15:00:00Z",
};

export const approvedLeave: LeaveRequest = {
  ...waitingLeave,
  id: "approved",
  status: "approved",
  start_date: "2027-02-01",
  end_date: "2027-02-04",
  working_days: 4,
  decision: {
    decided_by: { id: "maya", name: "Maya Chen" },
    // Already 13 January in UTC, still the 12th in Toronto
    decided_at: "2027-01-13T02:00:00Z",
    comment: "Enjoy the snow.",
    is_override: false,
  },
};

export const saraPayroll: Payroll = {
  period: "2026-12",
  gross_cents: 620000,
  deductions_cents: 148800,
  net_cents: 471200,
  currency: "CAD",
  pay_date: "2026-12-31",
  bank_account_last4: "4822",
};

export const saraTicket: Ticket = {
  id: "ticket",
  reference: "HR-2026-0003",
  requester: { id: "sara", name: "Sara Khan" },
  category: "payroll",
  summary: "My December summary is missing.",
  status: "open",
  reply: null,
  created_at: "2026-12-30T14:05:00Z",
};

export const leavePolicy: Policy = {
  id: "policy",
  title: "Annual leave",
  category: "leave",
  version: "1.0",
  effective_date: "2027-01-01",
  readers: "everyone",
  status: "published",
  file_name: "annual-leave.pdf",
  can_open: true,
};
