import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, Employee, Project, Task, TaskStatus } from "@/types";

import { CreateTaskForm } from "./create-task-form";

const STATUS_VARIANT: Record<TaskStatus, "success" | "secondary" | "warning" | "destructive" | "outline"> = {
  TODO: "outline",
  IN_PROGRESS: "warning",
  REVIEW: "secondary",
  BLOCKED: "destructive",
  COMPLETED: "success",
  CANCELLED: "secondary",
};

const CAN_ASSIGN_ROLES = new Set(["ADMIN", "HR", "MANAGER"]);

export default async function TasksPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");
  const canAssign = CAN_ASSIGN_ROLES.has(currentUser.role);

  const [tasks, projects, employees] = await Promise.all([
    serverApiFetch<Task[]>("/api/tasks"),
    serverApiFetch<Project[]>("/api/projects"),
    serverApiFetch<Employee[]>("/api/employees"),
  ]);
  const projectById = new Map(projects.map((p) => [p.id, p]));
  const employeeById = new Map(employees.map((e) => [e.id, e]));

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Tasks</h1>
        <span className="text-sm text-muted-foreground">{tasks.length} total</span>
      </div>

      {canAssign && <CreateTaskForm projects={projects} employees={employees} />}

      <Card>
        <CardHeader>
          <CardTitle>All Tasks</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-6 py-3 font-medium">Title</th>
                <th className="px-6 py-3 font-medium">Project</th>
                <th className="px-6 py-3 font-medium">Assignee</th>
                <th className="px-6 py-3 font-medium">Due</th>
                <th className="px-6 py-3 font-medium">Priority</th>
                <th className="px-6 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {tasks.map((task) => (
                <tr key={task.id} className="cursor-pointer hover:bg-accent/50">
                  <td className="px-6 py-3 font-medium">
                    <Link href={`/dashboard/tasks/${task.id}`} className="block">
                      {task.title}
                    </Link>
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">
                    {projectById.get(task.project_id)?.name ?? "—"}
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">
                    {task.assignee_ids.length === 0
                      ? "Unassigned"
                      : task.assignee_ids
                          .map((id) => employeeById.get(id)?.full_name)
                          .filter(Boolean)
                          .join(", ")}
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">
                    {task.due_date ? new Date(task.due_date).toLocaleDateString() : "—"}
                  </td>
                  <td className="px-6 py-3">
                    <Badge variant="outline">{task.priority}</Badge>
                  </td>
                  <td className="px-6 py-3">
                    <Badge variant={STATUS_VARIANT[task.status]}>{task.status.replace("_", " ")}</Badge>
                  </td>
                </tr>
              ))}
              {tasks.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-muted-foreground">
                    No tasks yet.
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
