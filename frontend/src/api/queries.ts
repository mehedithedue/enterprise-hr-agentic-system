import {
  MutationCache,
  QueryCache,
  QueryClient,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useRef } from "react";

import { ApiError, api } from "./client";
import type {
  Account,
  AccountWithPassword,
  AuditRecord,
  Candidate,
  ChatSummary,
  LeaveCheck,
  LeaveRequest,
  List,
  Me,
  NewLeaveDates,
  Notification,
  Payroll,
  Person,
  Policy,
  PolicyHits,
  Profile,
  Readers,
  Role,
  SavedChat,
  Ticket,
  TicketCategory,
  TicketStatus,
  YearBalance,
} from "./types";

const ME = ["me"];
const PROFILE = ["profile"];
const ACCOUNTS = ["accounts"];
const LEAVE_BALANCE = ["leave-balance"];
const LEAVE_REQUESTS = ["leave-requests"];
const NOTIFICATIONS = ["notifications"];
const TICKETS = ["tickets"];
const POLICIES = ["policies"];
const CHAT_LIST = ["chat-list"];

export function createQueryClient(): QueryClient {
  // A session can end at any time. Whichever request notices first brings back the sign-in page.
  const onError = (error: unknown) => noticeSignedOut(client, error);
  const client = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        retryDelay: 500,
        // A refusal stays a refusal. Only try again when the server didn't answer properly.
        retry: (failures, error) =>
          failures < 1 && error instanceof ApiError && (error.status === 0 || error.status >= 500),
      },
    },
  });
  return client;
}

export function noticeSignedOut(client: QueryClient, error: unknown) {
  if (error instanceof ApiError && error.code === "not_signed_in") forgetEverything(client);
}

/** On a shared computer, the next person must not see the last person's data. */
function forgetEverything(client: QueryClient) {
  client.removeQueries({ predicate: (query) => query.queryKey[0] !== ME[0] });
  client.setQueryData(ME, null);
}

export function useMe() {
  return useQuery({
    queryKey: ME,
    queryFn: async (): Promise<Me | null> => {
      try {
        return await api<Me>("/auth/me");
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null;
        throw error;
      }
    },
  });
}

export function useSignIn() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (credentials: { email: string; password: string }) =>
      api<Me>("/auth/sign-in", { method: "POST", body: credentials }),
    onSuccess: (me) => client.setQueryData(ME, me),
  });
}

export function useSignOut() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>("/auth/sign-out", { method: "POST" }),
    onSuccess: () => forgetEverything(client),
  });
}

export function useChangePassword() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (change: { current_password: string; new_password: string }) =>
      api<void>("/auth/change-password", { method: "POST", body: change }),
    onSuccess: () => client.invalidateQueries({ queryKey: ME }),
  });
}

export function useMyProfile() {
  return useQuery({ queryKey: PROFILE, queryFn: () => api<Profile>("/me/profile") });
}

export function useUpdateContact() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (contact: { phone: string; address: string }) =>
      api<Profile>("/me/contact", { method: "PATCH", body: contact }),
    onSuccess: (profile) => client.setQueryData(PROFILE, profile),
  });
}

/** Without a year, the server chooses the one we are in. */
export function useLeaveBalance(year?: number) {
  return useQuery({
    queryKey: [...LEAVE_BALANCE, year ?? "this year"],
    queryFn: () => api<YearBalance>(`/me/leave-balance${year ? `?year=${year}` : ""}`),
  });
}

export function useMyLeaveRequests() {
  return useQuery({
    queryKey: LEAVE_REQUESTS,
    queryFn: () => api<List<LeaveRequest>>("/leave-requests"),
  });
}

/** Waiting for this person's decision, or their direct reports' leave, or everyone's for HR. */
export function useLeaveRequests(scope: "assigned" | "team" | "all") {
  return useQuery({
    queryKey: [...LEAVE_REQUESTS, scope],
    queryFn: () => api<List<LeaveRequest>>(`/leave-requests?scope=${scope}`),
  });
}

/** One step for one request, such as a decision. Lists and balances may change with it. */
function useLeaveStep<Body extends object | void>(id: string, step: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: Body) =>
      api<LeaveRequest>(`/leave-requests/${id}/${step}`, {
        method: "POST",
        body: body ?? undefined,
      }),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: LEAVE_BALANCE });
      client.invalidateQueries({ queryKey: LEAVE_REQUESTS });
    },
  });
}

type Outcome = "approved" | "rejected";

export const useWithdraw = (id: string) => useLeaveStep<void>(id, "withdraw");
export const useDecide = (id: string) =>
  useLeaveStep<{ decision: Outcome; comment: string | null }>(id, "decision");
export const useOverride = (id: string) =>
  useLeaveStep<{ decision: Outcome; reason: string }>(id, "override");
export const useAssignApprover = (id: string) =>
  useLeaveStep<{ approver_id: string }>(id, "approver");

/** Who HR can choose from for this request. */
export function useApprovers(id: string) {
  return useQuery({
    queryKey: [...LEAVE_REQUESTS, id, "approvers"],
    queryFn: () => api<List<Person>>(`/leave-requests/${id}/approvers`),
  });
}

/** Asks the server whether these dates are possible. It saves nothing. */
export function useLeaveCheck(dates: NewLeaveDates | null) {
  return useQuery({
    queryKey: [...LEAVE_REQUESTS, "check", dates],
    queryFn: () =>
      api<LeaveCheck>("/leave-requests/check", { method: "POST", body: dates ?? undefined }),
    enabled: dates !== null,
  });
}

/** Prepares the request, then sends it. */
export function useRequestLeave() {
  const client = useQueryClient();
  // Trying the same details again must reach the same request, even if the first answer got lost.
  const attempt = useRef({ details: "", key: "", id: "" });

  return useMutation({
    mutationFn: async (details: NewLeaveDates & { note: string | null }) => {
      const same = JSON.stringify(details);
      if (attempt.current.details !== same) {
        attempt.current = { details: same, key: crypto.randomUUID(), id: "" };
      }
      const current = attempt.current;
      if (!current.id) {
        const draft = await api<LeaveRequest>("/leave-requests", { method: "POST", body: details });
        current.id = draft.id;
      }
      return api<LeaveRequest>(`/leave-requests/${current.id}/submit`, {
        method: "POST",
        headers: { "Idempotency-Key": current.key },
      });
    },
    onSuccess: () => {
      client.invalidateQueries({ queryKey: LEAVE_BALANCE });
      client.invalidateQueries({ queryKey: LEAVE_REQUESTS });
    },
  });
}

export function useNotifications() {
  return useQuery({
    queryKey: NOTIFICATIONS,
    queryFn: () => api<List<Notification>>("/notifications"),
    // Other people cause these, so look again now and then.
    refetchInterval: 60_000,
  });
}

export function useMarkRead() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api<void>(`/notifications/${id}/read`, { method: "POST" }),
    onSuccess: () => client.invalidateQueries({ queryKey: NOTIFICATIONS }),
  });
}

export function useAuditHistory() {
  return useQuery({
    queryKey: ["audit"],
    queryFn: () => api<List<AuditRecord>>("/audit"),
    staleTime: 0,
  });
}

export function useMyPayroll() {
  return useQuery({ queryKey: ["payroll"], queryFn: () => api<Payroll>("/me/payroll") });
}

/** Your own, or everyone's for HR. The server decides which. */
export function useTickets() {
  return useQuery({ queryKey: TICKETS, queryFn: () => api<List<Ticket>>("/tickets") });
}

export function useCreateTicket() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (ticket: { category: TicketCategory; summary: string }) =>
      api<Ticket>("/tickets", { method: "POST", body: ticket }),
    onSuccess: () => client.invalidateQueries({ queryKey: TICKETS }),
  });
}

export function useAnswerTicket(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (answer: { status: TicketStatus; reply: string }) =>
      api<Ticket>(`/tickets/${id}`, { method: "PATCH", body: answer }),
    onSuccess: () => client.invalidateQueries({ queryKey: TICKETS }),
  });
}

export function usePolicies() {
  return useQuery({ queryKey: POLICIES, queryFn: () => api<List<Policy>>("/policies") });
}

export function usePolicy(id: string) {
  return useQuery({
    queryKey: [...POLICIES, id],
    queryFn: () => api<Policy>(`/policies/${id}`),
  });
}

export function usePolicySearch(words: string) {
  return useQuery({
    queryKey: [...POLICIES, "search", words],
    queryFn: () => api<PolicyHits>(`/policies/search?q=${encodeURIComponent(words)}`),
    retry: false, // The server already tries more than once.
  });
}

export function useAddPolicy() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (policy: FormData) =>
      api<Policy>("/policies", { method: "POST", body: policy }),
    onSuccess: () => client.invalidateQueries({ queryKey: POLICIES }),
  });
}

function useChangePolicy<Change>(id: string, send: (change: Change) => Promise<Policy>) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: async (policy) => {
      await client.cancelQueries({ queryKey: POLICIES });
      client.setQueryData([...POLICIES, id], policy);
      // The list and earlier searches changed too, and so did a version it replaced.
      client.invalidateQueries({
        queryKey: POLICIES,
        predicate: (query) => query.queryKey[1] !== id,
      });
    },
  });
}

export function useMovePolicy(id: string) {
  return useChangePolicy(id, (step: "publish" | "retire") =>
    api<Policy>(`/policies/${id}/${step}`, { method: "POST" }),
  );
}

export function useChangeReaders(id: string) {
  return useChangePolicy(id, (readers: Readers) =>
    api<Policy>(`/policies/${id}`, { method: "PATCH", body: { readers } }),
  );
}

/** Never from memory: the chat grows on its own page, and access may have changed. */
export function useSavedChat(id?: string) {
  return useQuery({
    queryKey: ["chats", id],
    queryFn: () => api<SavedChat>(`/chats/${id}`),
    enabled: id !== undefined,
    staleTime: Infinity, // While it is open, the page itself knows more than the server's copy
    gcTime: 0,
  });
}

/** Asked again each time the list opens, because a new chat may have started. */
export function useChats() {
  return useQuery({
    queryKey: CHAT_LIST,
    queryFn: () => api<List<ChatSummary>>("/chats"),
    staleTime: 0,
  });
}

export function useDeleteChat(id: string, onDeleted: () => void) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => api<void>(`/chats/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      onDeleted();
      return client.invalidateQueries({ queryKey: CHAT_LIST });
    },
  });
}

export function useAccounts() {
  return useQuery({ queryKey: ACCOUNTS, queryFn: () => api<List<Account>>("/accounts") });
}

export function useCandidates() {
  return useQuery({
    queryKey: [...ACCOUNTS, "candidates"],
    queryFn: () => api<List<Candidate>>("/accounts/candidates"),
  });
}

export function useCreateAccount() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (account: { employee_id: string; email: string; role: Role }) =>
      api<AccountWithPassword>("/accounts", { method: "POST", body: account }),
    onSuccess: () => client.invalidateQueries({ queryKey: ACCOUNTS }),
  });
}

export function useChangeAccount(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (change: { role: Role } | { active: boolean }) =>
      api<Account>(`/accounts/${id}`, { method: "PATCH", body: change }),
    onSuccess: () => client.invalidateQueries({ queryKey: ACCOUNTS }),
  });
}

export function useResetPassword(id: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      api<AccountWithPassword>(`/accounts/${id}/reset-password`, { method: "POST" }),
    onSuccess: () => client.invalidateQueries({ queryKey: ACCOUNTS }),
  });
}
