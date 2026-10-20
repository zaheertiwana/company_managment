import Link from "next/link";
import { notFound } from "next/navigation";

import { BackButton } from "@/components/dashboard/back-button";
import { DeleteButton } from "@/components/dashboard/delete-button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, DailyWorkUpdate, Employee, Milestone, Project, Task } from "@/types";

import { TaskDetailsCard } from "./task-details-card";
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

  const [project, employees, relatedWork, milestones] = await Promise.all([
    serverApiFetch<Project>(`/api/projects/${task.project_id}`).catch(() => null),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
    serverApiFetch<DailyWorkUpdate[]>(`/api/daily-work?task_id=${task.id}`).catch(() => [] as DailyWorkUpdate[]),
    serverApiFetch<Milestone[]>(`/api/milestones?project_id=${task.project_id}`).catch(() => [] as Milestone[]),
  ]);
  const assignees = employees.filter((e) => task.assignee_ids.includes(e.id));
  const creator = employees.find((e) => e.id === task.created_by);

  const canFullyManage =
    currentUser.role === "ADMIN" ||
    currentUser.role === "HR" ||
    (currentUser.role === "MANAGER" && project?.manager_id === currentUser.employee_id);
  const isAssignee = Boolean(currentUser.employee_id && task.assignee_ids.includes(currentUser.employee_id));
  const canUpdateStatus = canFullyManage || isAssignee;

  return (
    <div className="flex flex-col gap-6">
      <BackButton fallbackHref="/dashboard/tasks" />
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

      <TaskDetailsCard
        task={task}
        assignees={assignees}
        creator={creator}
        employees={employees}
        milestones={milestones}
        canEdit={canFullyManage}
      />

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
