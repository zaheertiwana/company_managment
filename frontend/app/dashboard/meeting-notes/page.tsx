import { Card, CardContent } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, MeetingNote, Project } from "@/types";

import { CreateMeetingNoteForm } from "./create-meeting-note-form";
import { MeetingNoteItem } from "./meeting-note-item";

export default async function MeetingNotesPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  if (!["ADMIN", "HR", "MANAGER"].includes(currentUser.role)) {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-2xl font-semibold">Meeting Notes</h1>
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            Only Admin, HR, and Managers can access meeting notes.
          </CardContent>
        </Card>
      </div>
    );
  }

  const [notes, projects] = await Promise.all([
    serverApiFetch<MeetingNote[]>("/api/meeting-notes"),
    serverApiFetch<Project[]>("/api/projects").catch(() => [] as Project[]),
  ]);
  const projectById = new Map(projects.map((p) => [p.id, p]));

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Meeting Notes</h1>

      <CreateMeetingNoteForm projects={projects} />

      {notes.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            No meeting notes yet.
          </CardContent>
        </Card>
      ) : (
        <div className="flex flex-col gap-4">
          {notes.map((note) => (
            <MeetingNoteItem
              key={note.id}
              note={note}
              projectName={note.project_id ? projectById.get(note.project_id)?.name : undefined}
              projects={projects}
              canEdit
            />
          ))}
        </div>
      )}
    </div>
  );
}
