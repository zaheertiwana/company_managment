import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { AuditLogEntry, CompanyReport, CurrentUser, EmployeeReport } from "@/types";

function StatCard({ label, value }: { label: string; value: number | string }) {
  return (
    <Card>
      <CardContent className="p-4">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="text-2xl font-semibold">{value}</p>
      </CardContent>
    </Card>
  );
}

export default async function ReportsPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");
  const canSeeCompanyReport = currentUser.role === "ADMIN" || currentUser.role === "HR";

  const [companyReport, myReport, auditLogs] = await Promise.all([
    canSeeCompanyReport
      ? serverApiFetch<CompanyReport>("/api/reports/company").catch(() => null)
      : Promise.resolve(null),
    currentUser.employee_id
      ? serverApiFetch<EmployeeReport>(`/api/reports/employee/${currentUser.employee_id}`).catch(() => null)
      : Promise.resolve(null),
    currentUser.role === "ADMIN"
      ? serverApiFetch<AuditLogEntry[]>("/api/audit-logs").catch(() => [] as AuditLogEntry[])
      : Promise.resolve([] as AuditLogEntry[]),
  ]);

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Reports</h1>

      {companyReport && (
        <Card>
          <CardHeader>
            <CardTitle>Company Overview</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
              <StatCard label="Employees" value={companyReport.total_employees} />
              <StatCard label="Active Employees" value={companyReport.active_employees} />
              <StatCard label="Present Today" value={companyReport.present_today} />
              <StatCard label="Active Projects" value={companyReport.active_projects} />
              <StatCard label="Completed Projects" value={companyReport.completed_projects} />
              <StatCard label="Upcoming Projects" value={companyReport.upcoming_projects} />
              <StatCard label="Clients" value={companyReport.total_clients} />
              <StatCard label="Services" value={companyReport.total_services} />
              <StatCard label="Total Tasks" value={companyReport.total_tasks} />
              <StatCard label="Completed Tasks" value={companyReport.completed_tasks} />
              <StatCard label="Pending Tasks" value={companyReport.pending_tasks} />
            </div>
          </CardContent>
        </Card>
      )}

      {myReport && (
        <Card>
          <CardHeader>
            <CardTitle>My Activity — {myReport.full_name}</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
              <StatCard label="Projects" value={myReport.project_count} />
              <StatCard label="Tasks" value={myReport.task_count} />
              <StatCard label="Completed Tasks" value={myReport.completed_task_count} />
              <StatCard label="Pending Tasks" value={myReport.pending_task_count} />
              <StatCard label="Hours Logged" value={myReport.total_hours_logged} />
              <StatCard label="Present Days" value={myReport.attendance_present} />
            </div>
          </CardContent>
        </Card>
      )}

      {currentUser.role === "ADMIN" && (
        <Card>
          <CardHeader>
            <CardTitle>Audit Log</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <table className="w-full text-sm">
              <thead className="border-b border-border text-left text-muted-foreground">
                <tr>
                  <th className="px-6 py-3 font-medium">When</th>
                  <th className="px-6 py-3 font-medium">Action</th>
                  <th className="px-6 py-3 font-medium">Entity</th>
                  <th className="px-6 py-3 font-medium">Change</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="px-6 py-3 text-muted-foreground">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="px-6 py-3 font-medium">{log.action}</td>
                    <td className="px-6 py-3 text-muted-foreground">{log.entity_type}</td>
                    <td className="px-6 py-3 text-xs text-muted-foreground">
                      {log.old_value && <span>from {JSON.stringify(log.old_value)} </span>}
                      {log.new_value && <span>to {JSON.stringify(log.new_value)}</span>}
                    </td>
                  </tr>
                ))}
                {auditLogs.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-6 py-8 text-center text-muted-foreground">
                      No audit log entries yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
