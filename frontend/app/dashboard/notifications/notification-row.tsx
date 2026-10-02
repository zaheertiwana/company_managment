"use client";

import { useRouter } from "next/navigation";
import Link from "next/link";

import type { AppNotification } from "@/types";

function timeAgo(iso: string) {
  const minutes = Math.floor((Date.now() - new Date(iso).getTime()) / 60000);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return new Date(iso).toLocaleDateString();
}

/** Where clicking this notification should take you, if anywhere. */
function entityLink(n: AppNotification): string | null {
  if (!n.entity_type) return null;
  switch (n.entity_type) {
    case "task":
      return n.entity_id ? `/dashboard/tasks/${n.entity_id}` : null;
    case "project":
      return n.entity_id ? `/dashboard/projects/${n.entity_id}` : null;
    case "leave_request":
      return "/dashboard/leave-requests";
    case "meeting_note":
      return "/dashboard/meeting-notes";
    default:
      return null;
  }
}

export function NotificationRow({ notification }: { notification: AppNotification }) {
  const router = useRouter();
  const href = entityLink(notification);

  const markRead = async () => {
    if (notification.is_read) return;
    await fetch(`/api/notifications/${notification.id}/read`, { method: "PUT" });
    router.refresh();
  };

  const content = (
    <div className="flex items-start justify-between gap-4 px-6 py-4">
      <div className="flex flex-col gap-0.5">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium">{notification.title}</span>
          {!notification.is_read && <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-primary" />}
        </div>
        {notification.message && <p className="text-sm text-muted-foreground">{notification.message}</p>}
      </div>
      <span className="shrink-0 text-xs text-muted-foreground">{timeAgo(notification.created_at)}</span>
    </div>
  );

  if (href) {
    return (
      <Link href={href} onClick={markRead} className="block transition-colors hover:bg-accent/50">
        {content}
      </Link>
    );
  }

  return (
    <button onClick={markRead} className="block w-full text-left transition-colors hover:bg-accent/50">
      {content}
    </button>
  );
}
