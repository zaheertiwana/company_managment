import Link from "next/link";
import { ArrowRight } from "lucide-react";

import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { PublicProject, PublicService, PublicStats, PublicTeamMember } from "@/types";

export default async function HomePage() {
  const [services, projects, stats, team] = await Promise.all([
    serverApiFetch<PublicService[]>("/api/public/services"),
    serverApiFetch<PublicProject[]>("/api/public/projects"),
    serverApiFetch<PublicStats>("/api/public/stats"),
    serverApiFetch<PublicTeamMember[]>("/api/public/team"),
  ]);

  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <section className="flex flex-col items-center gap-6 px-6 py-24 text-center">
        <h1 className="max-w-3xl text-4xl font-bold tracking-tight md:text-6xl">
          We build software, AI automation, and digital products.
        </h1>
        <p className="max-w-xl text-muted-foreground md:text-lg">
          A software and AI studio delivering web development, automation, and design work
          for clients across industries.
        </p>
        <Button asChild size="lg">
          <Link href="/contact">
            Start a Project <ArrowRight className="h-4 w-4" />
          </Link>
        </Button>
      </section>

      <section className="grid grid-cols-2 gap-6 border-y border-border px-6 py-10 text-center md:grid-cols-4 md:px-12">
        <Stat label="Completed Projects" value={stats.completed_projects} />
        <Stat label="Clients Served" value={stats.active_clients} />
        <Stat label="Services Offered" value={stats.services_offered} />
        <Stat label="Team Members" value={stats.team_size} />
      </section>

      <section className="px-6 py-20 md:px-12">
        <div className="mb-10 flex items-end justify-between">
          <div>
            <h2 className="text-2xl font-semibold">What We Do</h2>
            <p className="text-muted-foreground">Services we deliver, drawn straight from our project history.</p>
          </div>
          <Link href="/services" className="text-sm text-primary hover:underline">
            View all services →
          </Link>
        </div>
        {services.length === 0 ? (
          <p className="text-muted-foreground">Services will appear here once published.</p>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {services.map((service) => (
              <Card key={service.id}>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base">{service.name}</CardTitle>
                    <Badge variant="secondary">{service.category}</Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">{service.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </section>

      <section className="bg-secondary/40 px-6 py-20 md:px-12">
        <div className="mb-10 flex items-end justify-between">
          <div>
            <h2 className="text-2xl font-semibold">Featured Projects</h2>
            <p className="text-muted-foreground">A sample of what we've delivered.</p>
          </div>
          <Link href="/projects" className="text-sm text-primary hover:underline">
            View all projects →
          </Link>
        </div>
        {projects.length === 0 ? (
          <p className="text-muted-foreground">Projects will appear here once published.</p>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {projects.slice(0, 3).map((project) => (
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
                    <Badge variant="outline" className="w-fit">
                      {project.status.replace("_", " ")}
                    </Badge>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="px-6 py-20 md:px-12">
        <div className="mb-10">
          <h2 className="text-2xl font-semibold">Our Team</h2>
          <p className="text-muted-foreground">The people behind the work.</p>
        </div>
        <div className="grid grid-cols-2 gap-6 sm:grid-cols-3 lg:grid-cols-5">
          {team.slice(0, 5).map((member) => (
            <div key={member.full_name} className="flex flex-col items-center gap-2 text-center">
              <div className="flex h-16 w-16 items-center justify-center rounded-full bg-secondary text-lg font-semibold">
                {member.full_name.charAt(0)}
              </div>
              <p className="text-sm font-medium">{member.full_name}</p>
              <p className="text-xs text-muted-foreground">{member.designation}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-t border-border px-6 py-20 text-center md:px-12">
        <h2 className="text-2xl font-semibold">Ready to build something?</h2>
        <p className="mt-2 text-muted-foreground">Tell us about your project and we'll get back to you.</p>
        <Button asChild size="lg" className="mt-6">
          <Link href="/contact">Get In Touch</Link>
        </Button>
      </section>

      <SiteFooter />
    </main>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <p className="text-3xl font-bold">{value}</p>
      <p className="text-sm text-muted-foreground">{label}</p>
    </div>
  );
}
