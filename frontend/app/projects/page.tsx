import Link from "next/link";

import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { PublicProject } from "@/types";

export default async function PublicProjectsPage() {
  const projects = await serverApiFetch<PublicProject[]>("/api/public/projects");

  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <section className="px-6 py-20 md:px-12">
        <h1 className="text-3xl font-bold md:text-4xl">Projects</h1>
        <p className="mt-2 max-w-xl text-muted-foreground">A selection of what we've built for our clients.</p>

        {projects.length === 0 ? (
          <p className="mt-10 text-muted-foreground">No public projects yet.</p>
        ) : (
          <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {projects.map((project) => (
              <Link key={project.id} href={`/projects/${project.slug}`}>
                <Card className="h-full transition-colors hover:border-primary">
                  <CardHeader>
                    <CardTitle className="text-base">{project.name}</CardTitle>
                    {project.client_industry && (
                      <p className="text-sm text-muted-foreground">{project.client_industry}</p>
                    )}
                  </CardHeader>
                  <CardContent className="flex flex-col gap-2">
                    <p className="line-clamp-2 text-sm text-muted-foreground">{project.description}</p>
                    <div className="flex flex-wrap items-center gap-1.5 pt-1">
                      <Badge variant="outline">{project.status.replace("_", " ")}</Badge>
                      {project.services.slice(0, 2).map((s) => (
                        <Badge key={s} variant="secondary">
                          {s}
                        </Badge>
                      ))}
                    </div>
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
