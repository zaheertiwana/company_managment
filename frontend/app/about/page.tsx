import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";
import { serverApiFetch } from "@/lib/server-api";
import type { PublicStats } from "@/types";

export default async function AboutPage() {
  const stats = await serverApiFetch<PublicStats>("/api/public/stats");

  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <section className="mx-auto flex max-w-3xl flex-col gap-6 px-6 py-20 md:px-12">
        <h1 className="text-3xl font-bold md:text-4xl">About Us</h1>
        <p className="text-muted-foreground">
          We're a software and AI studio focused on building practical, well-engineered
          products — web platforms, automation pipelines, and AI-driven tools — for
          clients who need real systems shipped, not prototypes.
        </p>
        <p className="text-muted-foreground">
          Our team works across backend engineering, AI development, and product design,
          collaborating closely with clients from initial requirements through to
          long-term support.
        </p>

        <div className="grid grid-cols-2 gap-6 rounded-lg border border-border p-6 sm:grid-cols-4">
          <div>
            <p className="text-2xl font-bold">{stats.completed_projects}</p>
            <p className="text-sm text-muted-foreground">Completed Projects</p>
          </div>
          <div>
            <p className="text-2xl font-bold">{stats.active_clients}</p>
            <p className="text-sm text-muted-foreground">Clients Served</p>
          </div>
          <div>
            <p className="text-2xl font-bold">{stats.services_offered}</p>
            <p className="text-sm text-muted-foreground">Services Offered</p>
          </div>
          <div>
            <p className="text-2xl font-bold">{stats.team_size}</p>
            <p className="text-sm text-muted-foreground">Team Members</p>
          </div>
        </div>
      </section>

      <SiteFooter />
    </main>
  );
}
