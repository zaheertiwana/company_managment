import Image from "next/image";
import { notFound } from "next/navigation";

import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";
import { Badge } from "@/components/ui/badge";
import { ApiError, serverApiFetch } from "@/lib/server-api";
import type { PublicProject } from "@/types";

export default async function PublicProjectDetailPage({ params }: { params: { slug: string } }) {
  let project: PublicProject;
  try {
    project = await serverApiFetch<PublicProject>(`/api/public/projects/${params.slug}`);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <article className="mx-auto flex max-w-3xl flex-col gap-8 px-6 py-20 md:px-12">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="outline">{project.status.replace("_", " ")}</Badge>
            {project.client_industry && <Badge variant="secondary">{project.client_industry}</Badge>}
          </div>
          <h1 className="mt-4 text-3xl font-bold md:text-4xl">{project.name}</h1>
          {project.client_company && (
            <p className="mt-2 text-muted-foreground">Client: {project.client_company}</p>
          )}
        </div>

        {project.description && <p className="text-muted-foreground">{project.description}</p>}

        <div className="grid grid-cols-2 gap-6 rounded-lg border border-border p-6 sm:grid-cols-3">
          {project.duration_days !== null && (
            <div>
              <p className="text-lg font-semibold">{project.duration_days} days</p>
              <p className="text-sm text-muted-foreground">Duration</p>
            </div>
          )}
          {project.start_date && (
            <div>
              <p className="text-lg font-semibold">{new Date(project.start_date).toLocaleDateString()}</p>
              <p className="text-sm text-muted-foreground">Started</p>
            </div>
          )}
          {project.end_date && (
            <div>
              <p className="text-lg font-semibold">{new Date(project.end_date).toLocaleDateString()}</p>
              <p className="text-sm text-muted-foreground">Completed</p>
            </div>
          )}
        </div>

        {project.services.length > 0 && (
          <div>
            <h2 className="mb-2 text-lg font-semibold">Services</h2>
            <div className="flex flex-wrap gap-2">
              {project.services.map((s) => (
                <Badge key={s} variant="secondary">
                  {s}
                </Badge>
              ))}
            </div>
          </div>
        )}

        {project.technologies && project.technologies.length > 0 && (
          <div>
            <h2 className="mb-2 text-lg font-semibold">Technologies</h2>
            <div className="flex flex-wrap gap-2">
              {project.technologies.map((t) => (
                <Badge key={t} variant="outline">
                  {t}
                </Badge>
              ))}
            </div>
          </div>
        )}

        {project.screenshots.length > 0 && (
          <div>
            <h2 className="mb-2 text-lg font-semibold">Screenshots</h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {project.screenshots.map((url) => (
                <div key={url} className="relative aspect-video overflow-hidden rounded-md border border-border">
                  <Image src={url} alt={project.name} fill className="object-cover" unoptimized />
                </div>
              ))}
            </div>
          </div>
        )}
      </article>

      <SiteFooter />
    </main>
  );
}
