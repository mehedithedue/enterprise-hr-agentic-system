import {
  MutationCache,
  QueryCache,
  QueryClient,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { ApiError, api } from "./client";
import type {
  Account,
  AccountWithPassword,
  Candidate,
  List,
  Me,
  Payroll,
  Profile,
  Role,
  YearBalance,
} from "./types";

const ME = ["me"];
const PROFILE = ["profile"];
const ACCOUNTS = ["accounts"];

export function createQueryClient(): QueryClient {
  // A session can end at any time. Whichever request notices first brings back the sign-in page.
  const onError = (error: unknown) => {
    if (error instanceof ApiError && error.code === "not_signed_in") forgetEverything(client);
  };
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
    queryKey: ["leave-balance", year ?? "this year"],
    queryFn: () => api<YearBalance>(`/me/leave-balance${year ? `?year=${year}` : ""}`),
  });
}

export function useMyPayroll() {
  return useQuery({ queryKey: ["payroll"], queryFn: () => api<Payroll>("/me/payroll") });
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
