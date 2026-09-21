import { notFound } from "next/navigation";

import { DeleteButton } from "@/components/dashboard/delete-button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, serverApiFetch } from "@/lib/server-api";
import type {
  Attendance,
  CurrentUser,
  DailyWorkUpdate,
  Department,
  Employee,
  Project,
  Task,
} from "@/types";

const CAN_DELETE_ROLES = new Set(["ADMIN", "HR"]);

const STATUS_VARIANT: Record<Employee["employment_status"], "success" | "secondary" | "warning" | "destructive"> = {
  ACTIVE: "success",
  ON_LEAVE: "warning",
  INACTIVE: "secondary",
  TERMINATED: "destructive",
};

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

export default async function EmployeeDetailPage({ params }: { params: { id: string } }) {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  let employee: Employee;
  try {
    employee = await serverApiFetch<Employee>(`/api/employees/${params.id}`);
  } catch (err) {
    if (err instanceof ApiError && (err.status === 404 || err.status === 403)) notFound();
    throw err;
  }

  const [projects, tasks, dailyWork, attendance, departments, allEmployees] = await Promise.all([
    serverApiFetch<Project[]>(`/api/employees/${params.id}/projects`).catch(() => [] as Project[]),
    serverApiFetch<Task[]>(`/api/tasks?employee_id=${params.id}`).catch(() => [] as Task[]),
    serverApiFetch<DailyWorkUpdate[]>(`/api/daily-work?employee_id=${params.id}`).catch(() => [] as DailyWorkUpdate[]),
    serverApiFetch<Attendance[]>(`/api/attendance?employee_id=${params.id}`).catch(() => [] as Attendance[]),
    serverApiFetch<Department[]>("/api/departments").catch(() => [] as Department[]),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);

  const department = departments.find((d) => d.id === employee.department_id);
  const manager = allEmployees.find((e) => e.id === employee.manager_id);
  const totalHours = dailyWork.reduce((sum, entry) => sum + entry.hours_worked, 0);
  const completedTasks = tasks.filter((t) => t.status === "COMPLETED").length;
  const canDelete = CAN_DELETE_ROLES.has(currentUser.role);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold">{employee.full_name}</h1>
            <Badge variant={STATUS_VARIANT[employee.employment_status]}>{employee.employment_status}</Badge>
          </div>
          <p className="text-muted-foreground">
            {employee.designation ?? "—"} · {employee.employee_code}
            {department && <> · {department.name}</>}
          </p>
        </div>
        {canDelete && (
          <DeleteButton
            url={`/api/employees/${employee.id}`}
            confirmMessage={`Remove ${employee.full_name}? This is a soft delete — the record and their history are preserved but they'll disappear from active listings.`}
            redirectTo="/dashboard/employees"
          />
        )}
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatCard label="Projects" value={projects.length} />
        <StatCard label="Tasks" value={tasks.length} />
        <StatCard label="Completed Tasks" value={completedTasks} />
        <StatCard label="Hours Logged" value={totalHours} />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-3">
          <div>
            <p className="text-muted-foreground">Phone</p>
            <p>{employee.phone ?? "—"}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Manager</p>
            <p>{manager?.full_name ?? "—"}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Joined</p>
            <p>{employee.joining_date ? new Date(employee.joining_date).toLocaleDateString() : "—"}</p>
          </div>
          {employee.bio && (
            <div className="sm:col-span-3">
              <p className="text-muted-foreground">Bio</p>
              <p>{employee.bio}</p>
            </div>
          )}
          {employee.skills && employee.skills.length > 0 && (
            <div className="sm:col-span-3">
              <p className="mb-1 text-muted-foreground">Skills</p>
              <div className="flex flex-wrap gap-1.5">
                {employee.skills.map((s) => (
                  <Badge key={s} variant="outline">
                    {s}
                  </Badge>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Projects</CardTitle>
        </CardHeader>
        <CardContent>
          {projects.length === 0 ? (
            <p className="text-sm text-muted-foreground">Not assigned to any projects yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {projects.map((p) => (
                <Badge key={p.id} variant="secondary">
                  {p.name}
                </Badge>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Tasks</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {tasks.length === 0 ? (
            <p className="px-6 py-8 text-center text-sm text-muted-foreground">No tasks assigned.</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="border-b border-border text-left text-muted-foreground">
                <tr>
                  <th className="px-6 py-3 font-medium">Title</th>
                  <th className="px-6 py-3 font-medium">Status</th>
                  <th className="px-6 py-3 font-medium">Due</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {tasks.map((t) => (
                  <tr key={t.id}>
                    <td className="px-6 py-3 font-medium">{t.title}</td>
                    <td className="px-6 py-3">
                      <Badge variant="outline">{t.status.replace("_", " ")}</Badge>
                    </td>
                    <td className="px-6 py-3 text-muted-foreground">
                      {t.due_date ? new Date(t.due_date).toLocaleDateString() : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Work History</CardTitle>
        </CardHeader>
        <CardContent>
          {dailyWork.length === 0 ? (
            <p className="text-sm text-muted-foreground">No daily work submitted yet.</p>
          ) : (
            <ul className="flex flex-col divide-y divide-border">
              {dailyWork.map((entry) => (
                <li key={entry.id} className="flex flex-col gap-1 py-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">
                      {new Date(entry.work_date).toLocaleDateString()}
                    </span>
                    <span className="text-xs text-muted-foreground">{entry.hours_worked}h</span>
                  </div>
                  <p className="text-sm text-muted-foreground">{entry.description}</p>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Attendance</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {attendance.length === 0 ? (
            <p className="px-6 py-8 text-center text-sm text-muted-foreground">No attendance records.</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="border-b border-border text-left text-muted-foreground">
                <tr>
                  <th className="px-6 py-3 font-medium">Date</th>
                  <th className="px-6 py-3 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {attendance.slice(0, 10).map((rec) => (
                  <tr key={rec.id}>
                    <td className="px-6 py-3">{new Date(rec.work_date).toLocaleDateString()}</td>
                    <td className="px-6 py-3">
                      <Badge variant="outline">{rec.status.replace("_", " ")}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
