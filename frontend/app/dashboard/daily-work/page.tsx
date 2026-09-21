import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, DailyWorkStatus, DailyWorkUpdate, Employee, Project, Task } from "@/types";

import { DailyWorkForm } from "./daily-work-form";

const STATUS_VARIANT: Record<DailyWorkStatus, "success" | "secondary" | "warning" | "destructive"> = {
  COMPLETED: "success",
  IN_PROGRESS: "warning",
  BLOCKED: "destructive",
};

const CAN_LOG_FOR_OTHERS = new Set(["ADMIN", "HR"]);

function timeAgo(iso: string) {
  const diffMs = Date.now() - new Date(iso).getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return new Date(iso).toLocaleDateString();
}

export default async function DailyWorkPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");
  const canLogForOthers = CAN_LOG_FOR_OTHERS.has(currentUser.role);

  const [entries, projects, tasks, employees] = await Promise.all([
    serverApiFetch<DailyWorkUpdate[]>("/api/daily-work"),
    serverApiFetch<Project[]>("/api/projects"),
    serverApiFetch<Task[]>("/api/tasks"),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);
  const projectById = new Map(projects.map((p) => [p.id, p]));
  const taskById = new Map(tasks.map((t) => [t.id, t]));
  const employeeById = new Map(employees.map((e) => [e.id, e]));

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Daily Work</h1>

      <DailyWorkForm projects={projects} tasks={tasks} employees={canLogForOthers ? employees : undefined} />

      <Card>
        <CardHeader>
          <CardTitle>Team Activity</CardTitle>
        </CardHeader>
        <CardContent>
          {entries.length === 0 ? (
            <p className="text-sm text-muted-foreground">No daily work submitted yet.</p>
          ) : (
            <ul className="flex flex-col divide-y divide-border">
              {entries.map((entry) => {
                const employee = employeeById.get(entry.employee_id);
                const project = projectById.get(entry.project_id);
                const task = entry.task_id ? taskById.get(entry.task_id) : null;
                return (
                  <li key={entry.id} className="flex flex-col gap-1 py-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="font-medium">{employee?.full_name ?? "Someone"}</span>
                        {employee?.designation && (
                          <span className="ml-2 text-sm text-muted-foreground">{employee.designation}</span>
                        )}
                      </div>
                      <span className="text-xs text-muted-foreground">{timeAgo(entry.created_at)}</span>
                    </div>
                    <p className="text-sm">{entry.description}</p>
                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      {project && <Badge variant="outline">{project.name}</Badge>}
                      {task && <Badge variant="outline">{task.title}</Badge>}
                      <Badge variant={STATUS_VARIANT[entry.status]}>{entry.status.replace("_", " ")}</Badge>
                      <span className="text-xs text-muted-foreground">{entry.hours_worked}h</span>
                      {entry.progress_percentage !== null && (
                        <span className="text-xs text-muted-foreground">{entry.progress_percentage}%</span>
                      )}
                    </div>
                    {entry.blockers && (
                      <p className="text-sm text-destructive">Blocked: {entry.blockers}</p>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
