import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, DailyWorkUpdate, Employee, Project, Task } from "@/types";

import { DailyWorkForm } from "./daily-work-form";
import { DailyWorkItem } from "./daily-work-item";

const CAN_LOG_FOR_OTHERS = new Set(["ADMIN", "HR"]);
const CAN_EDIT_ANY = new Set(["ADMIN", "HR"]);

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

      <DailyWorkForm
        projects={projects}
        tasks={tasks}
        employees={canLogForOthers ? employees : undefined}
        allowSelf={!currentUser.is_super_admin}
      />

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
                const canEdit =
                  CAN_EDIT_ANY.has(currentUser.role) || entry.employee_id === currentUser.employee_id;
                return (
                  <DailyWorkItem
                    key={entry.id}
                    entry={entry}
                    employeeName={employee?.full_name ?? "Someone"}
                    employeeDesignation={employee?.designation}
                    projectName={project?.name}
                    taskTitle={task?.title}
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
