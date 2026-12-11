import { redirect } from "next/navigation";

import { ChangePasswordButton } from "@/components/dashboard/change-password-button";
import { LogoutButton } from "@/components/dashboard/logout-button";
import { NotificationBell } from "@/components/dashboard/notification-bell";
import { PORTAL_LOCKED, PortalWarning } from "@/components/dashboard/portal-warning";
import { Sidebar } from "@/components/dashboard/sidebar";
import { ToastProvider } from "@/components/ui/toast-provider";
import { ApiError, serverApiFetch } from "@/lib/server-api";
import type { AppNotification, CurrentUser } from "@/types";

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  let user: CurrentUser;
  try {
    user = await serverApiFetch<CurrentUser>("/api/auth/me");
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) redirect("/login");
    throw err;
  }

  // Signed-in users see only the warning: no sidebar, header or page content.
  if (PORTAL_LOCKED) return <PortalWarning />;

  const notifications = await serverApiFetch<AppNotification[]>("/api/notifications").catch(
    () => [] as AppNotification[]
  );

  return (
    <ToastProvider>
      <div className="flex min-h-screen">
        <Sidebar role={user.role} />
        <div className="flex flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-border px-6 py-4">
            <div className="text-sm text-muted-foreground">
              Signed in as <span className="font-medium text-foreground">{user.email}</span>{" "}
              <span className="rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold text-secondary-foreground">
                {user.role}
              </span>
            </div>
            <div className="flex items-center gap-1">
              <NotificationBell notifications={notifications} />
              <ChangePasswordButton />
              <LogoutButton />
            </div>
          </header>
          <main className="flex-1 bg-background p-6">{children}</main>
        </div>
      </div>
    </ToastProvider>
  );
}
