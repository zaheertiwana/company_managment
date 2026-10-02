import { Card, CardContent } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, Service } from "@/types";

import { CreateServiceForm } from "./create-service-form";
import { ServiceCard } from "./service-card";

export default async function ServicesPage() {
  const [currentUser, services] = await Promise.all([
    serverApiFetch<CurrentUser>("/api/auth/me"),
    serverApiFetch<Service[]>("/api/services"),
  ]);
  const canEdit = currentUser.role === "ADMIN";

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Services</h1>
        <span className="text-sm text-muted-foreground">{services.length} total</span>
      </div>

      {canEdit && <CreateServiceForm />}

      {services.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            {canEdit ? "No services yet. Create one above." : "No services yet."}
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {services.map((service) => (
            <ServiceCard key={service.id} service={service} canEdit={canEdit} />
          ))}
        </div>
      )}
    </div>
  );
}
