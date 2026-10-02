import Image from "next/image";
import Link from "next/link";
import {
  LayoutDashboard,
  Users,
  FolderKanban,
  ListChecks,
  Clock,
  NotebookPen,
  CalendarOff,
  Building2,
  Wrench,
  FileBarChart,
  Settings,
  StickyNote,
  Bell,
  MessageSquare,
} from "lucide-react";

import { MessagesNavBadge } from "@/components/dashboard/messages-nav-badge";
import type { UserRole } from "@/types";

const NAV_ITEMS: { href: string; label: string; icon: typeof LayoutDashboard; roles?: UserRole[] }[] = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/employees", label: "Employees", icon: Users },
  { href: "/dashboard/projects", label: "Projects", icon: FolderKanban },
  { href: "/dashboard/tasks", label: "Tasks", icon: ListChecks },
  { href: "/dashboard/messages", label: "Messages", icon: MessageSquare },
  { href: "/dashboard/attendance", label: "Attendance", icon: Clock },
  { href: "/dashboard/daily-work", label: "Daily Work", icon: NotebookPen },
  { href: "/dashboard/leave-requests", label: "Leave Requests", icon: CalendarOff },
  { href: "/dashboard/meeting-notes", label: "Meeting Notes", icon: StickyNote, roles: ["ADMIN", "HR", "MANAGER"] },
  { href: "/dashboard/clients", label: "Clients", icon: Building2, roles: ["ADMIN", "HR", "MANAGER"] },
  { href: "/dashboard/services", label: "Services", icon: Wrench },
  { href: "/dashboard/reports", label: "Reports", icon: FileBarChart },
  { href: "/dashboard/notifications", label: "Notifications", icon: Bell },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

export function Sidebar({ role }: { role: UserRole }) {
  const items = NAV_ITEMS.filter((item) => !item.roles || item.roles.includes(role));

  return (
    <aside className="hidden w-64 shrink-0 border-r border-border bg-card px-4 py-6 md:block">
      <div className="mb-8 px-2">
        <Image src="/logo.png" alt="IMTA" width={335} height={199} className="h-9 w-auto" priority />
      </div>
      <nav className="flex flex-col gap-1">
        {items.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
          >
            <Icon className="h-4 w-4" />
            {label}
            {href === "/dashboard/messages" && <MessagesNavBadge />}
          </Link>
        ))}
      </nav>
    </aside>
  );
}
