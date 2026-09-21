import Link from "next/link";

import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { PublicProject } from "@/types";

export default async function CaseStudiesPage() {
  const projects = await serverApiFetch<PublicProject[]>("/api/public/projects");
  const caseStudies = projects.filter((p) => p.status === "COMPLETED");

  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <section className="px-6 py-20 md:px-12">
        <h1 className="text-3xl font-bold md:text-4xl">Case Studies</h1>
        <p className="mt-2 max-w-xl text-muted-foreground">
          Completed projects, with the problem, approach, and outcome.
        </p>

        {caseStudies.length === 0 ? (
          <p className="mt-10 text-muted-foreground">
            No case studies published yet — completed projects marked public will appear here.
          </p>
        ) : (
          <div className="mt-10 grid grid-cols-1 gap-6 lg:grid-cols-2">
            {caseStudies.map((project) => (
              <Link key={project.id} href={`/projects/${project.slug}`}>
                <Card className="h-full transition-colors hover:border-primary">
                  <CardHeader>
                    <CardTitle>{project.name}</CardTitle>
                    <p className="text-sm text-muted-foreground">
                      {project.client_company} · {project.client_industry}
                    </p>
                  </CardHeader>
                  <CardContent className="flex flex-col gap-3">
                    <p className="text-sm text-muted-foreground">{project.description}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {project.services.map((s) => (
                        <Badge key={s} variant="secondary">
                          {s}
                        </Badge>
                      ))}
                    </div>
                    {project.duration_days !== null && (
                      <p className="text-xs text-muted-foreground">Delivered in {project.duration_days} days</p>
                    )}
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </section>

      <SiteFooter />
    </main>
  );
}
