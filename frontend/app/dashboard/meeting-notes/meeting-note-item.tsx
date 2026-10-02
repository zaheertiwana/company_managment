"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Pencil, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import { MultiEmployeeSelect } from "@/components/dashboard/multi-employee-select";
import type { Employee, MeetingNote, Project } from "@/types";

export function MeetingNoteItem({
  note,
  projectName,
  projects,
  employees,
  attendeeNames,
  canEdit,
}: {
  note: MeetingNote;
  projectName: string | undefined;
  projects: Project[];
  employees: Employee[];
  attendeeNames: string[];
  canEdit: boolean;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [projectId, setProjectId] = useState(note.project_id ?? "");
  const [title, setTitle] = useState(note.title);
  const [meetingDate, setMeetingDate] = useState(note.meeting_date);
  const [attendeeIds, setAttendeeIds] = useState<string[]>(note.attendee_ids);
  const [attendees, setAttendees] = useState(note.attendees ?? "");
  const [notes, setNotes] = useState(note.notes);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch(`/api/meeting-notes/${note.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: projectId || null,
          title,
          meeting_date: meetingDate,
          attendee_ids: attendeeIds,
          attendees: attendees || null,
          notes,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update note";
        setError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }
      setEditing(false);
      toast({ variant: "success", title: "Meeting note updated" });
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  const remove = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch(`/api/meeting-notes/${note.id}`, { method: "DELETE" });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        const message = typeof data?.detail === "string" ? data.detail : "Failed to delete note";
        setError(message);
        toast({ variant: "destructive", title: "Delete failed", description: message });
        return;
      }
      setConfirmOpen(false);
      toast({ variant: "success", title: "Meeting note deleted" });
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (editing) {
    return (
      <Card>
        <CardContent className="flex flex-col gap-3 p-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="flex flex-col gap-1.5">
              <Label>Title</Label>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label>Date</Label>
              <Input type="date" value={meetingDate} onChange={(e) => setMeetingDate(e.target.value)} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label>Project</Label>
              <select
                value={projectId}
                onChange={(e) => setProjectId(e.target.value)}
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
              >
                <option value="">No project (internal meeting)</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label>Attendees (employees — newly added ones get notified)</Label>
              <MultiEmployeeSelect employees={employees} selected={attendeeIds} onChange={setAttendeeIds} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label>Other attendees (not in the system)</Label>
              <Input value={attendees} onChange={(e) => setAttendees(e.target.value)} />
            </div>
          </div>
          <div className="flex flex-col gap-1.5">
            <Label>Notes / Minutes</Label>
            <textarea
              rows={4}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
            />
          </div>
          {error && <p className="text-sm text-destructive">{error}</p>}
          <div className="flex gap-2">
            <Button size="sm" onClick={save} disabled={submitting}>
              {submitting ? "Saving..." : "Save"}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
              Cancel
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between">
          <div>
            <CardTitle className="text-base">{note.title}</CardTitle>
            <p className="text-sm text-muted-foreground">
              {new Date(note.meeting_date).toLocaleDateString()}
              {projectName && <> · {projectName}</>}
              {!note.project_id && <> · Internal meeting</>}
            </p>
          </div>
          {canEdit && (
            <div className="flex gap-1">
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => setEditing(true)}>
                <Pencil className="h-3.5 w-3.5" />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7 text-destructive"
                onClick={() => setConfirmOpen(true)}
                disabled={submitting}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </Button>
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-2">
        {(attendeeNames.length > 0 || note.attendees) && (
          <div className="flex flex-wrap gap-1.5">
            {attendeeNames.map((name) => (
              <Badge key={name} variant="secondary">
                {name}
              </Badge>
            ))}
            {note.attendees?.split(",").map((a) => (
              <Badge key={a.trim()} variant="outline">
                {a.trim()}
              </Badge>
            ))}
          </div>
        )}
        <p className="whitespace-pre-wrap text-sm">{note.notes}</p>
        {error && <p className="text-sm text-destructive">{error}</p>}
      </CardContent>
      <ConfirmDialog
        open={confirmOpen}
        title="Confirm delete"
        message={`Delete meeting note "${note.title}"?`}
        confirmLabel="Delete"
        destructive
        pending={submitting}
        onConfirm={remove}
        onCancel={() => setConfirmOpen(false)}
      />
    </Card>
  );
}
