import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { PublicService } from "@/types";

export default async function PublicServicesPage() {
  const services = await serverApiFetch<PublicService[]>("/api/public/services");

  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <section className="px-6 py-20 md:px-12">
        <h1 className="text-3xl font-bold md:text-4xl">Services</h1>
        <p className="mt-2 max-w-xl text-muted-foreground">
          What we offer, across development, AI, automation, and design.
        </p>

        {services.length === 0 ? (
          <p className="mt-10 text-muted-foreground">No services published yet.</p>
        ) : (
          <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {services.map((service) => (
              <Card key={service.id}>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base">{service.name}</CardTitle>
                    <Badge variant="secondary">{service.category}</Badge>
                  </div>
                </CardHeader>
                <CardContent className="flex flex-col gap-3">
                  <p className="text-sm text-muted-foreground">{service.description}</p>
                  {service.technologies && service.technologies.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {service.technologies.map((tech) => (
                        <Badge key={tech} variant="outline">
                          {tech}
                        </Badge>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </section>

      <SiteFooter />
    </main>
  );
}
