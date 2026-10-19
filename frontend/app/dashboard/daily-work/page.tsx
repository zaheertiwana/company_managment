import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatBusinessDate } from "@/lib/datetime";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, DailyWorkUpdate, Employee } from "@/types";

import { DailyWorkForm } from "./daily-work-form";
import { DailyWorkItem } from "./daily-work-item";

const CAN_EDIT_ANY = new Set(["HR"]);

export default async function DailyWorkPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  if (currentUser.role === "ADMIN") {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-2xl font-semibold">Daily Work</h1>
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            Not for Admin. Admins do not submit daily work — use{" "}
            <a href="/dashboard/work-report" className="font-medium text-foreground underline underline-offset-4">
              Work Report
            </a>{" "}
            to review submissions.
          </CardContent>
        </Card>
      </div>
    );
  }

  const [entries, employees] = await Promise.all([
    serverApiFetch<DailyWorkUpdate[]>("/api/daily-work"),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);
  const employeeById = new Map(employees.map((e) => [e.id, e]));

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Daily Work</h1>

      <DailyWorkForm />

      <Card>
        <CardHeader>
          <CardTitle>Recent Submissions</CardTitle>
        </CardHeader>
        <CardContent>
          {entries.length === 0 ? (
            <p className="text-sm text-muted-foreground">No daily work submitted yet.</p>
          ) : (
            <ul className="flex flex-col divide-y divide-border">
              {entries.map((entry) => {
                const employee = employeeById.get(entry.employee_id);
                const canEdit =
                  CAN_EDIT_ANY.has(currentUser.role) || entry.employee_id === currentUser.employee_id;
                return (
                  <DailyWorkItem
                    key={entry.id}
                    entry={entry}
                    employeeName={employee?.full_name ?? "Someone"}
                    employeeDesignation={employee?.designation}
                    workDate={formatBusinessDate(entry.work_date)}
                    canEdit={canEdit}
                  />
                );
              })}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
