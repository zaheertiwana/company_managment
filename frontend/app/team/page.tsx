import { SiteFooter } from "@/components/public/site-footer";
import { SiteHeader } from "@/components/public/site-header";
import { Card, CardContent } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { PublicTeamMember } from "@/types";

export default async function TeamPage() {
  const team = await serverApiFetch<PublicTeamMember[]>("/api/public/team");

  return (
    <main className="flex min-h-screen flex-col">
      <SiteHeader />

      <section className="px-6 py-20 md:px-12">
        <h1 className="text-3xl font-bold md:text-4xl">Our Team</h1>
        <p className="mt-2 max-w-xl text-muted-foreground">The people who build and deliver our projects.</p>

        {team.length === 0 ? (
          <p className="mt-10 text-muted-foreground">No team members published yet.</p>
        ) : (
          <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {team.map((member) => (
              <Card key={member.full_name}>
                <CardContent className="flex flex-col items-center gap-3 p-6 text-center">
                  <div className="flex h-20 w-20 items-center justify-center rounded-full bg-secondary text-2xl font-semibold">
                    {member.full_name.charAt(0)}
                  </div>
                  <div>
                    <p className="font-medium">{member.full_name}</p>
                    {member.designation && <p className="text-sm text-muted-foreground">{member.designation}</p>}
                  </div>
                  {member.bio && <p className="text-sm text-muted-foreground">{member.bio}</p>}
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
