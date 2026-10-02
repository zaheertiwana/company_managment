import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { AppNotification } from "@/types";

import { MarkAllReadButton } from "./mark-all-read-button";
import { NotificationRow } from "./notification-row";

export default async function NotificationsPage() {
  const notifications = await serverApiFetch<AppNotification[]>("/api/notifications");
  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Notifications</h1>
        {unreadCount > 0 && <MarkAllReadButton />}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            {notifications.length} total{unreadCount > 0 && ` · ${unreadCount} unread`}
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col divide-y divide-border p-0">
          {notifications.length === 0 ? (
            <p className="px-6 py-8 text-center text-muted-foreground">No notifications yet.</p>
          ) : (
            notifications.map((n) => <NotificationRow key={n.id} notification={n} />)
          )}
        </CardContent>
      </Card>
    </div>
  );
}
