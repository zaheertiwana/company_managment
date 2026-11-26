import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatBusinessDate } from "@/lib/datetime";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, Employee, WorkReport } from "@/types";

import { WorkReportExportButton } from "./export-button";
import { WorkReportFilters, type WorkReportMode } from "./filters";

const VIEW_ROLES = new Set(["ADMIN", "HR", "MANAGER"]);

function todayIso() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

function currentMonthValue() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}`;
}

export default async function WorkReportPage({
  searchParams,
}: {
  searchParams: {
    mode?: string;
    day?: string;
    month?: string;
    employee_id?: string;
  };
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

  const mode: WorkReportMode = searchParams.mode === "month" ? "month" : "day";
  const day = searchParams.day?.trim() || todayIso();
  const month = searchParams.month?.trim() || currentMonthValue();
  const employeeId = searchParams.employee_id?.trim() || "all";

  const query = new URLSearchParams();
  if (mode === "day") {
    query.set("day", day);
  } else {
    const [year, monthNum] = month.split("-");
    query.set("year", year);
    query.set("month", String(Number(monthNum)));
  }
  if (employeeId !== "all") {
    query.set("employee_id", employeeId);
  }

  const qs = query.toString();
  const [report, employees] = await Promise.all([
    serverApiFetch<WorkReport>(`/api/reports/work?${qs}`),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);

  const filterLabel =
    mode === "day"
      ? `Day: ${formatBusinessDate(day)}`
      : `Month: ${month}`;
  const employeeLabel =
    employeeId === "all"
      ? "All employees"
      : employees.find((e) => e.id === employeeId)?.full_name ?? "Selected employee";

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Work Report</h1>
          <p className="text-sm text-muted-foreground">
            Daily work by employee. {filterLabel} · {employeeLabel}
          </p>
        </div>
        <WorkReportExportButton queryString={qs} />
      </div>

      <WorkReportFilters
        mode={mode}
        day={day}
        month={month}
        employeeId={employeeId}
        employees={employees}
      />

      <Card>
        <CardHeader>
          <CardTitle>Submissions ({report.entries.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-6 py-3 font-medium">Employee</th>
                <th className="px-6 py-3 font-medium">Code</th>
                <th className="px-6 py-3 font-medium">Date</th>
                <th className="px-6 py-3 font-medium">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {report.entries.map((entry) => (
                <tr key={entry.id}>
                  <td className="px-6 py-3 font-medium">{entry.full_name}</td>
                  <td className="px-6 py-3 text-muted-foreground">{entry.employee_code}</td>
                  <td className="px-6 py-3 text-muted-foreground">
                    {formatBusinessDate(entry.work_date)}
                  </td>
                  <td className="max-w-xl px-6 py-3 text-muted-foreground">
                    <p className="whitespace-pre-wrap">{entry.description}</p>
                  </td>
                </tr>
              ))}
              {report.entries.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-6 py-8 text-center text-muted-foreground">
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
