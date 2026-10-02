import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { Client, ClientStatus, CurrentUser } from "@/types";

import { CreateClientForm } from "./create-client-form";

const STATUS_VARIANT: Record<ClientStatus, "success" | "secondary" | "warning"> = {
  ACTIVE: "success",
  PROSPECT: "warning",
  INACTIVE: "secondary",
};

export default async function ClientsPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  if (!["ADMIN", "HR", "MANAGER"].includes(currentUser.role)) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-2xl font-semibold">Clients</h1>
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            Only Admin, HR, and Managers can view client information.
          </CardContent>
        </Card>
      </div>
    );
  }

  const clients = await serverApiFetch<Client[]>("/api/clients");
  const canEdit = currentUser.role === "ADMIN";

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Clients</h1>
        <span className="text-sm text-muted-foreground">{clients.length} total</span>
      </div>

      {canEdit && <CreateClientForm />}

      {clients.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            {canEdit ? "No clients yet. Create one above." : "No clients yet."}
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {clients.map((client) => (
            <Link key={client.id} href={`/dashboard/clients/${client.id}`}>
              <Card className="h-full transition-colors hover:border-primary">
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <CardTitle className="text-base">{client.name}</CardTitle>
                    <Badge variant={STATUS_VARIANT[client.status]}>{client.status}</Badge>
                  </div>
                </CardHeader>
                <CardContent className="flex flex-col gap-1 text-sm text-muted-foreground">
                  {client.industry && <p>{client.industry}</p>}
                  {client.email && <p>{client.email}</p>}
                  {client.country && <p>{client.country}</p>}
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
