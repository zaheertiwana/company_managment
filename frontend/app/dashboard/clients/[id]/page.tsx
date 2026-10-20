import Link from "next/link";
import { notFound } from "next/navigation";

import { BackButton } from "@/components/dashboard/back-button";
import { DeleteButton } from "@/components/dashboard/delete-button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ApiError, serverApiFetch } from "@/lib/server-api";
import type { Client, ClientStatus, CurrentUser, Project, ProjectStatus } from "@/types";

import { ClientDetailsCard } from "./client-details-card";

const CLIENT_STATUS_VARIANT: Record<ClientStatus, "success" | "secondary" | "warning"> = {
  ACTIVE: "success",
  PROSPECT: "warning",
  INACTIVE: "secondary",
};

const PROJECT_STATUS_VARIANT: Record<ProjectStatus, "success" | "secondary" | "warning" | "destructive" | "outline"> = {
  UPCOMING: "outline",
  PLANNING: "secondary",
  IN_PROGRESS: "warning",
  ON_HOLD: "secondary",
  COMPLETED: "success",
  CANCELLED: "destructive",
};

export default async function ClientDetailPage({ params }: { params: { id: string } }) {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  if (!["ADMIN", "HR", "MANAGER"].includes(currentUser.role)) {
    return (
      <div className="flex flex-col gap-6">
        <BackButton fallbackHref="/dashboard" />
        <h1 className="text-2xl font-semibold">Clients</h1>
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            Only Admin, HR, and Managers can view client information.
          </CardContent>
        </Card>
      </div>
    );
  }

  let client: Client;
  try {
    client = await serverApiFetch<Client>(`/api/clients/${params.id}`);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  const allProjects = await serverApiFetch<Project[]>("/api/projects").catch(() => [] as Project[]);
  const clientProjects = allProjects.filter((p) => p.client_id === client.id);
  const completed = clientProjects.filter((p) => p.status === "COMPLETED").length;
  const active = clientProjects.filter((p) => p.status === "IN_PROGRESS").length;

  return (
    <div className="flex flex-col gap-6">
      <BackButton fallbackHref="/dashboard/clients" />
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold">{client.name}</h1>
            <Badge variant={CLIENT_STATUS_VARIANT[client.status]}>{client.status}</Badge>
          </div>
          <p className="text-muted-foreground">
            {client.company} {client.industry && <>· {client.industry}</>}
          </p>
        </div>
        {currentUser.role === "ADMIN" && (
          <DeleteButton
            url={`/api/clients/${client.id}`}
            confirmMessage={`Remove ${client.name}? This is a soft delete — their project history is preserved.`}
            redirectTo="/dashboard/clients"
          />
        )}
      </div>

      <div className="grid grid-cols-3 gap-4">
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-muted-foreground">Total Projects</p>
            <p className="text-2xl font-semibold">{clientProjects.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-muted-foreground">Active</p>
            <p className="text-2xl font-semibold">{active}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-muted-foreground">Completed</p>
            <p className="text-2xl font-semibold">{completed}</p>
          </CardContent>
        </Card>
      </div>

      <ClientDetailsCard client={client} canEdit={currentUser.role === "ADMIN"} />

      <Card>
        <CardHeader>
          <CardTitle>Projects</CardTitle>
        </CardHeader>
        <CardContent>
          {clientProjects.length === 0 ? (
            <p className="text-sm text-muted-foreground">No projects for this client yet.</p>
          ) : (
            <ul className="flex flex-col divide-y divide-border">
              {clientProjects.map((p) => (
                <li key={p.id} className="flex items-center justify-between py-3">
                  <Link href={`/dashboard/projects/${p.id}`} className="font-medium hover:underline">
                    {p.name}
                  </Link>
                  <Badge variant={PROJECT_STATUS_VARIANT[p.status]}>{p.status.replace("_", " ")}</Badge>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
