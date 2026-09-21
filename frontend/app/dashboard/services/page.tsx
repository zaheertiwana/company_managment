import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { Service } from "@/types";

export default async function ServicesPage() {
  const services = await serverApiFetch<Service[]>("/api/services");

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Services</h1>
        <span className="text-sm text-muted-foreground">{services.length} total</span>
      </div>

      {services.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            No services yet. Create one via POST /api/services.
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {services.map((service) => (
            <Card key={service.id}>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <CardTitle className="text-base">{service.name}</CardTitle>
                  <Badge variant="secondary">{service.category}</Badge>
                </div>
              </CardHeader>
              <CardContent className="flex flex-col gap-2 text-sm text-muted-foreground">
                {service.description && <p>{service.description}</p>}
                <div className="flex items-center gap-2">
                  <Badge variant={service.is_public ? "success" : "outline"}>
                    {service.is_public ? "Public" : "Internal"}
                  </Badge>
                  <Badge variant={service.status === "ACTIVE" ? "success" : "secondary"}>
                    {service.status}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
