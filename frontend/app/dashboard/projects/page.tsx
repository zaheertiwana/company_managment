import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { Client, CurrentUser, Employee, Project, ProjectStatus } from "@/types";

import { CreateProjectForm } from "./create-project-form";

const STATUS_VARIANT: Record<ProjectStatus, "success" | "secondary" | "warning" | "destructive" | "outline"> = {
  UPCOMING: "outline",
  PLANNING: "secondary",
  IN_PROGRESS: "warning",
  ON_HOLD: "secondary",
  COMPLETED: "success",
  CANCELLED: "destructive",
};

const CAN_CREATE_ROLES = new Set(["ADMIN", "HR", "MANAGER"]);

export default async function ProjectsPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");
  const canCreate = CAN_CREATE_ROLES.has(currentUser.role);

  const [projects, clients, employees] = await Promise.all([
    serverApiFetch<Project[]>("/api/projects"),
    canCreate ? serverApiFetch<Client[]>("/api/clients").catch(() => [] as Client[]) : Promise.resolve([] as Client[]),
    canCreate ? serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]) : Promise.resolve([] as Employee[]),
  ]);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Projects</h1>
        <span className="text-sm text-muted-foreground">{projects.length} total</span>
      </div>

      {canCreate && <CreateProjectForm clients={clients} employees={employees} />}

      {projects.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">No projects visible yet.</CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((project) => (
            <Link key={project.id} href={`/dashboard/projects/${project.id}`}>
              <Card className="h-full transition-colors hover:border-primary">
                <CardHeader>
                  <div className="flex items-start justify-between gap-2">
                    <CardTitle className="text-base">{project.name}</CardTitle>
                    <Badge variant={STATUS_VARIANT[project.status]}>{project.status.replace("_", " ")}</Badge>
                  </div>
                </CardHeader>
                <CardContent className="flex flex-col gap-2 text-sm text-muted-foreground">
                  {project.description && <p className="line-clamp-2">{project.description}</p>}
                  <div className="flex items-center gap-2">
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
                      <div
                        className="h-full bg-primary"
                        style={{ width: `${project.progress_percentage ?? 0}%` }}
                      />
                    </div>
                    <span className="shrink-0 text-xs">{project.progress_percentage ?? 0}%</span>
                  </div>
                  <div className="flex items-center gap-2 pt-1">
                    <Badge variant="outline">{project.priority}</Badge>
                    {project.is_public && <Badge variant="secondary">Public</Badge>}
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
