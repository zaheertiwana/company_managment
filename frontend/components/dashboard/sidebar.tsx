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
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/employees", label: "Employees", icon: Users },
  { href: "/dashboard/projects", label: "Projects", icon: FolderKanban },
  { href: "/dashboard/tasks", label: "Tasks", icon: ListChecks },
  { href: "/dashboard/attendance", label: "Attendance", icon: Clock },
  { href: "/dashboard/daily-work", label: "Daily Work", icon: NotebookPen },
  { href: "/dashboard/leave-requests", label: "Leave Requests", icon: CalendarOff },
  { href: "/dashboard/clients", label: "Clients", icon: Building2 },
  { href: "/dashboard/services", label: "Services", icon: Wrench },
  { href: "/dashboard/reports", label: "Reports", icon: FileBarChart },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  return (
    <aside className="hidden w-64 shrink-0 border-r border-border bg-card px-4 py-6 md:block">
      <div className="mb-8 px-2 text-lg font-semibold">Company Management</div>
      <nav className="flex flex-col gap-1">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
          >
            <Icon className="h-4 w-4" />
            {label}
          </Link>
        ))}
      </nav>
    </aside>
  );
}
