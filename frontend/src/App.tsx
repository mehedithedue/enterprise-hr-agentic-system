import { QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router";

import { createQueryClient, useMe } from "./api/queries";
import { LoadError } from "./components/Messages";
import { Shell } from "./components/Shell";
import { AccountsPage } from "./features/accounts/AccountsPage";
import { AuditPage } from "./features/audit/AuditPage";
import { ChangePasswordPage, FirstPasswordPage } from "./features/auth/ChangePasswordPage";
import { SignInPage } from "./features/auth/SignInPage";
import { AssistantPage } from "./features/assistant/AssistantPage";
import { AllLeavePage } from "./features/leave/AllLeavePage";
import { ApprovalsPage } from "./features/leave/ApprovalsPage";
import { LeavePage } from "./features/leave/LeavePage";
import { NotificationsPage } from "./features/notifications/NotificationsPage";
import { PayrollPage } from "./features/payroll/PayrollPage";
import { PoliciesPage } from "./features/policies/PoliciesPage";
import { PolicyPage } from "./features/policies/PolicyPage";
import { ProfilePage } from "./features/profile/ProfilePage";
import { SupportPage } from "./features/support/SupportPage";

function NotFoundPage() {
  return (
    <>
      <title>Page not found | HR Assistant</title>
      <h1 className="text-3xl font-medium">Page not found</h1>
      <Link to="/" className="mt-4 inline-block text-accent underline underline-offset-4">
        Go to your profile
      </Link>
    </>
  );
}

function Screens() {
  const { data: me, error, refetch } = useMe();

  if (error && !me) {
    return (
      <main className="grid min-h-dvh place-items-center p-6">
        <LoadError error={error} onRetry={refetch} />
      </main>
    );
  }
  if (me === undefined) return null; // A moment while the session is checked
  if (me === null) return <SignInPage />;
  if (me.must_change_password) return <FirstPasswordPage name={me.name.split(" ")[0] ?? me.name} />;

  return (
    <Shell me={me}>
      <Routes>
        <Route path="/" element={<ProfilePage me={me} />} />
        <Route path="/assistant/:chatId?" element={<AssistantPage />} />
        <Route path="/leave" element={<LeavePage />} />
        <Route path="/approvals" element={<ApprovalsPage />} />
        <Route path="/everyones-leave" element={<AllLeavePage />} />
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route path="/audit" element={<AuditPage />} />
        <Route path="/payroll" element={<PayrollPage />} />
        <Route path="/policies" element={<PoliciesPage me={me} />} />
        <Route path="/policies/:id" element={<PolicyPage me={me} />} />
        <Route path="/support" element={<SupportPage me={me} />} />
        <Route path="/accounts" element={<AccountsPage />} />
        <Route path="/password" element={<ChangePasswordPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Shell>
  );
}

export function App() {
  const [client] = useState(createQueryClient);
  return (
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <Screens />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
