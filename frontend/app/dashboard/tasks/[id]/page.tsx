import Link from "next/link";
import { notFound } from "next/navigation";

import { DeleteButton } from "@/components/dashboard/delete-button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, DailyWorkUpdate, Employee, Project, Task } from "@/types";

import { TaskStatusControl } from "./task-status-control";

export default async function TaskDetailPage({ params }: { params: { id: string } }) {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  let task: Task;
  try {
    task = await serverApiFetch<Task>(`/api/tasks/${params.id}`);
  } catch (err) {
    if (err instanceof ApiError && (err.status === 404 || err.status === 403)) notFound();
    throw err;
  }

  const [project, employees, relatedWork] = await Promise.all([
    serverApiFetch<Project>(`/api/projects/${task.project_id}`).catch(() => null),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
    serverApiFetch<DailyWorkUpdate[]>(`/api/daily-work?task_id=${task.id}`).catch(() => [] as DailyWorkUpdate[]),
  ]);
  const assignee = employees.find((e) => e.id === task.assigned_to);
  const creator = employees.find((e) => e.id === task.created_by);

  const canFullyManage =
    currentUser.role === "ADMIN" ||
    currentUser.role === "HR" ||
    (currentUser.role === "MANAGER" && project?.manager_id === currentUser.employee_id);
  const isAssignee = task.assigned_to === currentUser.employee_id;
  const canUpdateStatus = canFullyManage || isAssignee;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold">{task.title}</h1>
            <Badge variant="outline">{task.priority}</Badge>
          </div>
          {project && (
            <Link href={`/dashboard/projects/${project.id}`} className="text-sm text-primary hover:underline">
              {project.name}
            </Link>
          )}
        </div>
        {canFullyManage && (
          <DeleteButton
            url={`/api/tasks/${task.id}`}
            confirmMessage={`Delete task "${task.title}"? This is a soft delete — history is preserved.`}
            redirectTo="/dashboard/tasks"
          />
        )}
      </div>

      {task.description && <p className="text-muted-foreground">{task.description}</p>}

      <Card>
        <CardHeader>
          <CardTitle>Details</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
          <div>
            <p className="text-muted-foreground">Assigned To</p>
            <p>{assignee?.full_name ?? "Unassigned"}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Created By</p>
            <p>{creator?.full_name ?? "—"}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Due Date</p>
            <p>{task.due_date ? new Date(task.due_date).toLocaleDateString() : "—"}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Estimated / Actual Hours</p>
            <p>
              {task.estimated_hours ?? "—"} / {task.actual_hours ?? "—"}
            </p>
          </div>
        </CardContent>
      </Card>

      {canUpdateStatus ? (
        <Card>
          <CardHeader>
            <CardTitle>Update Status</CardTitle>
          </CardHeader>
          <CardContent>
            <TaskStatusControl taskId={task.id} currentStatus={task.status} />
          </CardContent>
        </Card>
      ) : (
        <div>
          <Badge variant="outline">{task.status.replace("_", " ")}</Badge>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Related Daily Work</CardTitle>
        </CardHeader>
        <CardContent>
          {relatedWork.length === 0 ? (
            <p className="text-sm text-muted-foreground">No daily work logged against this task yet.</p>
          ) : (
            <ul className="flex flex-col divide-y divide-border">
              {relatedWork.map((entry) => (
                <li key={entry.id} className="flex flex-col gap-1 py-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">
                      {employees.find((e) => e.id === entry.employee_id)?.full_name ?? "Someone"}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      {new Date(entry.work_date).toLocaleDateString()} · {entry.hours_worked}h
                    </span>
                  </div>
                  <p className="text-sm text-muted-foreground">{entry.description}</p>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
