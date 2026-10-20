import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { Employee, Project } from "@/types";

export default async function DashboardOverviewPage() {
  const [employees, projects] = await Promise.all([
    serverApiFetch<Employee[]>("/api/employees"),
    serverApiFetch<Project[]>("/api/projects"),
  ]);
  const active = employees.filter((e) => e.employment_status === "ACTIVE").length;
  const activeProjects = projects.filter((p) => p.status === "IN_PROGRESS").length;

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Overview</h1>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard label="Visible Employees" value={employees.length} />
        <StatCard label="Active Employees" value={active} />
        <StatCard label="Active Projects" value={activeProjects} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Employees</CardTitle>
        </CardHeader>
        <CardContent>
          {employees.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No employees visible yet. Create one via POST /api/employees.
            </p>
          ) : (
            <ul className="divide-y divide-border">
              {employees.map((emp) => (
                <li key={emp.id} className="flex items-center justify-between py-3">
                  <div>
                    <p className="font-medium">{emp.full_name}</p>
                    <p className="text-sm text-muted-foreground">
                      {emp.designation ?? "—"} · {emp.employee_code}
                    </p>
                  </div>
                  <span className="text-xs text-muted-foreground">{emp.employment_status}</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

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
