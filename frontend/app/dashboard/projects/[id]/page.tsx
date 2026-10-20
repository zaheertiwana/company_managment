import { notFound } from "next/navigation";

import { BackButton } from "@/components/dashboard/back-button";
import { DeleteButton } from "@/components/dashboard/delete-button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, serverApiFetch } from "@/lib/server-api";
import type { Client, CurrentUser, Document, Employee, Milestone, ProjectHistory, Service, Task } from "@/types";

import { ProjectDetailsCard } from "./project-details-card";
import { ProjectMedia } from "./project-media";
import { ProjectMilestones } from "./project-milestones";
import { ProjectTaskTimeline } from "./project-task-timeline";

export default async function ProjectDetailPage({ params }: { params: { id: string } }) {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  let history: ProjectHistory;
  try {
    history = await serverApiFetch<ProjectHistory>(`/api/projects/${params.id}/history`);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  const [employees, services, documents, clients, tasks, milestones] = await Promise.all([
    serverApiFetch<Employee[]>("/api/employees"),
    serverApiFetch<Service[]>("/api/services"),
    serverApiFetch<Document[]>(`/api/documents?entity_type=project&entity_id=${params.id}`).catch(
      () => [] as Document[]
    ),
    serverApiFetch<Client[]>("/api/clients").catch(() => [] as Client[]),
    serverApiFetch<Task[]>(`/api/tasks?project_id=${params.id}`).catch(() => [] as Task[]),
    serverApiFetch<Milestone[]>(`/api/milestones?project_id=${params.id}`).catch(() => [] as Milestone[]),
  ]);
  const employeeById = new Map(employees.map((e) => [e.id, e]));
  const serviceById = new Map(services.map((s) => [s.id, s]));
  const clientById = new Map(clients.map((c) => [c.id, c]));

  const { project } = history;
  const canEdit =
    currentUser.role === "ADMIN" ||
    currentUser.role === "HR" ||
    (currentUser.role === "MANAGER" && project.manager_id === currentUser.employee_id);
  const canDelete = canEdit;

  return (
    <div className="flex flex-col gap-6">
      <BackButton fallbackHref="/dashboard/projects" />
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold">{project.name}</h1>
            <Badge variant="outline">{project.status.replace("_", " ")}</Badge>
            <Badge variant="secondary">{project.priority}</Badge>
          </div>
          {project.description && <p className="mt-2 max-w-2xl text-muted-foreground">{project.description}</p>}
        </div>
        {canDelete && (
          <DeleteButton
            url={`/api/projects/${project.id}`}
            confirmMessage={`Delete "${project.name}"? This is a soft delete — history, tasks, and daily work are preserved.`}
            redirectTo="/dashboard/projects"
          />
        )}
      </div>

      <ProjectDetailsCard
        project={project}
        client={clientById.get(project.client_id ?? "")}
        clients={clients}
        employees={employees}
        members={history.members}
        canEdit={canEdit}
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard label="Team" value={history.members.length} />
        <StatCard label="Tasks" value={history.task_count} />
        <StatCard label="Completed Tasks" value={history.completed_task_count} />
        <StatCard label="Hours Logged" value={history.total_hours_logged} />
        <StatCard
          label="Milestones"
          value={`${milestones.filter((m) => m.status === "COMPLETED").length}/${milestones.length}`}
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Team</CardTitle>
          </CardHeader>
          <CardContent>
            {history.members.length === 0 ? (
              <p className="text-sm text-muted-foreground">No team members assigned yet.</p>
            ) : (
              <ul className="flex flex-col gap-2">
                {history.members.map((member) => {
                  const emp = employeeById.get(member.employee_id);
                  return (
                    <li key={member.id} className="flex items-center justify-between text-sm">
                      <span className="font-medium">{emp?.full_name ?? member.employee_id}</span>
                      <span className="text-muted-foreground">
                        {member.role_on_project ?? emp?.designation ?? "—"}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Services</CardTitle>
          </CardHeader>
          <CardContent>
            {history.service_ids.length === 0 ? (
              <p className="text-sm text-muted-foreground">No services linked yet.</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {history.service_ids.map((id) => (
                  <Badge key={id} variant="outline">
                    {serviceById.get(id)?.name ?? id}
                  </Badge>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <ProjectMedia projectId={project.id} documents={documents} />

      <ProjectMilestones projectId={project.id} milestones={milestones} canEdit={canEdit} />

      <ProjectTaskTimeline
        projectId={project.id}
        tasks={tasks}
        employees={employees}
        employeeById={employeeById}
        milestones={milestones}
        canEdit={canEdit}
      />

      <Card>
        <CardHeader>
          <CardTitle>Activity Log</CardTitle>
        </CardHeader>
        <CardContent>
          {history.timeline.length === 0 ? (
            <p className="text-sm text-muted-foreground">No activity recorded yet.</p>
          ) : (
            <ul className="flex flex-col gap-4 border-l border-border pl-4">
              {history.timeline.map((event) => (
                <li key={event.id}>
                  <p className="text-sm font-medium">{event.title}</p>
                  {event.description && <p className="text-sm text-muted-foreground">{event.description}</p>}
                  <p className="text-xs text-muted-foreground">
                    {new Date(event.event_date).toLocaleString()}
                  </p>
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
