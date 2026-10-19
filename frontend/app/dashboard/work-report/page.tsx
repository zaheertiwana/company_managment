import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatBusinessDate } from "@/lib/datetime";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, DailyWorkUpdate, Employee } from "@/types";

import { WorkReportFilters } from "./filters";

const VIEW_ROLES = new Set(["ADMIN", "HR", "MANAGER"]);

function todayIso() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

export default async function WorkReportPage({
  searchParams,
}: {
  searchParams: { day?: string; date_from?: string; date_to?: string };
}) {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  if (!VIEW_ROLES.has(currentUser.role)) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-2xl font-semibold">Work Report</h1>
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            Only Admin, HR, and Manager can view work reports.
          </CardContent>
        </Card>
      </div>
    );
  }

  const day = searchParams.day?.trim() || "";
  const dateFrom = day || searchParams.date_from?.trim() || "";
  const dateTo = day || searchParams.date_to?.trim() || "";

  const query = new URLSearchParams();
  if (dateFrom) query.set("date_from", dateFrom);
  if (dateTo) query.set("date_to", dateTo);
  if (!dateFrom && !dateTo) {
    const today = todayIso();
    query.set("date_from", today);
    query.set("date_to", today);
  }

  const qs = query.toString();
  const [entries, employees] = await Promise.all([
    serverApiFetch<DailyWorkUpdate[]>(`/api/daily-work${qs ? `?${qs}` : ""}`),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);

  const employeeById = new Map(employees.map((e) => [e.id, e]));

  const activeDay = day || (!searchParams.date_from && !searchParams.date_to ? todayIso() : "");
  const activeFrom = day ? "" : searchParams.date_from?.trim() || (!day && !searchParams.date_to ? todayIso() : "");
  const activeTo = day ? "" : searchParams.date_to?.trim() || (!day && !searchParams.date_from ? todayIso() : "");

  const filterLabel = day
    ? `Day: ${formatBusinessDate(day)}`
    : dateFrom || dateTo
      ? `Range: ${formatBusinessDate(dateFrom || null)} – ${formatBusinessDate(dateTo || null)}`
      : `Day: ${formatBusinessDate(todayIso())}`;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold">Work Report</h1>
        <p className="text-sm text-muted-foreground">
          Daily work submitted by users. {filterLabel}
        </p>
      </div>

      <WorkReportFilters day={activeDay} dateFrom={activeFrom} dateTo={activeTo} />

      <Card>
        <CardHeader>
          <CardTitle>Submissions ({entries.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-6 py-3 font-medium">Employee</th>
                <th className="px-6 py-3 font-medium">Date</th>
                <th className="px-6 py-3 font-medium">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {entries.map((entry) => {
                const employee = employeeById.get(entry.employee_id);
                return (
                  <tr key={entry.id}>
                    <td className="px-6 py-3 font-medium">{employee?.full_name ?? entry.employee_id}</td>
                    <td className="px-6 py-3 text-muted-foreground">{formatBusinessDate(entry.work_date)}</td>
                    <td className="max-w-xl px-6 py-3 text-muted-foreground">
                      <p className="whitespace-pre-wrap">{entry.description}</p>
                    </td>
                  </tr>
                );
              })}
              {entries.length === 0 && (
                <tr>
                  <td colSpan={3} className="px-6 py-8 text-center text-muted-foreground">
                    No daily work for this filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
