import {
  Bell,
  BookOpen,
  CalendarDays,
  CalendarRange,
  ClipboardCheck,
  History,
  KeyRound,
  LifeBuoy,
  LogOut,
  Menu,
  MessageSquareText,
  UserRound,
  UsersRound,
  WalletCards,
  X,
} from "lucide-react";
import { type ReactNode, useState } from "react";
import { NavLink, useMatch, useNavigate } from "react-router";

import { useNotifications, useSignOut } from "../api/queries";
import type { Me } from "../api/types";
import { Logo } from "./Logo";
import { roleName } from "./roles";

const icon = { size: 16, strokeWidth: 1.5, "aria-hidden": true };
const row =
  "flex h-9 w-full items-center gap-2 rounded-lg px-3 text-sm transition-colors duration-150";
const quietRow = `${row} text-ink-secondary hover:bg-raised hover:text-ink`;

function MenuLink({
  to,
  label,
  children,
}: {
  to: string;
  label?: string;
  children: ReactNode;
}) {
  return (
    <NavLink
      to={to}
      end
      aria-label={label}
      className={({ isActive }) =>
        isActive ? `${row} bg-raised font-medium text-ink shadow-hairline` : quietRow
      }
    >
      {children}
    </NavLink>
  );
}

function NotificationsLink() {
  const unread = useNotifications().data?.items.filter((item) => !item.read).length ?? 0;
  return (
    <MenuLink to="/notifications" label={unread ? `Notifications, ${unread} unread` : undefined}>
      <Bell {...icon} />
      Notifications
      {unread > 0 && (
        <span className="ml-auto text-xs font-medium text-accent tabular-nums">{unread}</span>
      )}
    </MenuLink>
  );
}

export function Shell({ me, children }: { me: Me; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const signOut = useSignOut();
  const navigate = useNavigate();
  const isChat = useMatch("/assistant/*") !== null; // It uses the full height and width

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[256px_1fr]">
      <header className="sticky top-0 z-10 flex h-14 items-center justify-between border-b border-line bg-card px-4 lg:hidden">
        <Logo />
        <button
          type="button"
          aria-expanded={open}
          aria-controls="main-menu"
          aria-label="Menu"
          onClick={() => setOpen(!open)}
          className="grid size-9 place-items-center rounded-lg text-ink-secondary hover:bg-raised"
        >
          {open ? <X {...icon} /> : <Menu {...icon} />}
        </button>
      </header>

      <nav
        id="main-menu"
        aria-label="Main menu"
        className={`${
          open ? "flex" : "hidden"
        } flex-col border-b border-line bg-card p-4 lg:sticky lg:top-0 lg:flex lg:h-dvh lg:border-r lg:border-b-0`}
      >
        <div className="mb-8 hidden h-9 items-center px-3 lg:flex">
          <Logo />
        </div>
        {me.permissions.includes("chat.use") && (
          <NavLink
            to="/assistant"
            onClick={() => setOpen(false)}
            className={({ isActive }) =>
              `${row} mb-4 shrink-0 font-medium shadow-control ${isActive ? "bg-raised" : "bg-card hover:bg-raised"}`
            }
          >
            <MessageSquareText {...icon} />
            Ask the assistant
          </NavLink>
        )}
        <div className="space-y-1" onClick={() => setOpen(false)}>
          <MenuLink to="/">
            <UserRound {...icon} />
            Your profile
          </MenuLink>
          {me.permissions.includes("notification.read") && <NotificationsLink />}
          {me.permissions.includes("leave_balance.read") && (
            <MenuLink to="/leave">
              <CalendarDays {...icon} />
              My leave
            </MenuLink>
          )}
          {me.permissions.includes("leave_request.decide") && (
            <MenuLink to="/approvals">
              <ClipboardCheck {...icon} />
              Approvals
            </MenuLink>
          )}
          {me.permissions.includes("leave_request.override") && (
            <MenuLink to="/everyones-leave">
              <CalendarRange {...icon} />
              Everyone's leave
            </MenuLink>
          )}
          {me.permissions.includes("payroll.read") && (
            <MenuLink to="/payroll">
              <WalletCards {...icon} />
              Payroll
            </MenuLink>
          )}
          {me.permissions.includes("policy.read") && (
            <MenuLink to="/policies">
              <BookOpen {...icon} />
              Policies
            </MenuLink>
          )}
          {me.permissions.includes("ticket.create") && (
            <MenuLink to="/support">
              <LifeBuoy {...icon} />
              Support
            </MenuLink>
          )}
          {me.permissions.includes("account.manage") && (
            <MenuLink to="/accounts">
              <UsersRound {...icon} />
              Accounts
            </MenuLink>
          )}
          {me.permissions.includes("audit.read") && (
            <MenuLink to="/audit">
              <History {...icon} />
              Audit history
            </MenuLink>
          )}
        </div>
        <div className="mt-6 border-t border-line pt-4 lg:mt-auto">
          <div className="mb-2 px-3 text-sm">
            <p className="truncate font-medium">{me.name}</p>
            <p className="text-ink-muted">{roleName(me.role)}</p>
          </div>
          <div className="space-y-1" onClick={() => setOpen(false)}>
            <MenuLink to="/password">
              <KeyRound {...icon} />
              Change password
            </MenuLink>
            <button
              type="button"
              className={quietRow}
              disabled={signOut.isPending}
              // The next person to sign in should start at their own first page.
              onClick={() => signOut.mutate(undefined, { onSuccess: () => navigate("/") })}
            >
              <LogOut {...icon} />
              Sign out
            </button>
          </div>
        </div>
      </nav>

      {isChat ? (
        <main className="h-[calc(100dvh-3.5rem)] min-w-0 lg:h-dvh">{children}</main>
      ) : (
        <main className="min-w-0 px-4 py-8 sm:px-8 lg:py-12">
          <div className="mx-auto max-w-6xl">{children}</div>
        </main>
      )}
    </div>
  );
}
