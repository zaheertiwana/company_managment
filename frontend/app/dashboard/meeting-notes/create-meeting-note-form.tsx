"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import { MultiEmployeeSelect } from "@/components/dashboard/multi-employee-select";
import type { Employee, Project } from "@/types";

const schema = z.object({
  project_id: z.string().optional(),
  title: z.string().min(1, "Title is required"),
  meeting_date: z.string().min(1, "Date is required"),
  attendees: z.string().optional(),
  notes: z.string().min(1, "Notes are required"),
});

type FormValues = z.infer<typeof schema>;

export function CreateMeetingNoteForm({ projects, employees }: { projects: Project[]; employees: Employee[] }) {
  const router = useRouter();
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [attendeeIds, setAttendeeIds] = useState<string[]>([]);
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/meeting-notes", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: values.project_id || null,
          title: values.title,
          meeting_date: values.meeting_date,
          attendee_ids: attendeeIds,
          attendees: values.attendees || null,
          notes: values.notes,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to save meeting note";
        setServerError(message);
        toast({ variant: "destructive", title: "Save failed", description: message });
        return;
      }
      toast({ variant: "success", title: "Meeting note saved", description: "Invited employees have been notified." });
      reset();
      setAttendeeIds([]);
      setOpen(false);
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (!open) {
    return (
      <Button onClick={() => setOpen(true)} size="sm" className="self-start">
        + New Meeting Note
      </Button>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New Meeting Note</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="title">Title</Label>
              <Input id="title" placeholder="e.g. Client kickoff call" {...register("title")} />
              {errors.title && <p className="text-sm text-destructive">{errors.title.message}</p>}
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="meeting_date">Date</Label>
              <Input id="meeting_date" type="date" {...register("meeting_date")} />
              {errors.meeting_date && <p className="text-sm text-destructive">{errors.meeting_date.message}</p>}
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="project_id">Project (optional)</Label>
              <select
                id="project_id"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("project_id")}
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

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label>Attendees (select employees — they'll be notified)</Label>
              <MultiEmployeeSelect employees={employees} selected={attendeeIds} onChange={setAttendeeIds} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="attendees">Other attendees (optional, not in the system)</Label>
              <Input id="attendees" placeholder="e.g. Client contact" {...register("attendees")} />
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="notes">Notes / Minutes</Label>
            <textarea
              id="notes"
              rows={4}
              className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              {...register("notes")}
            />
            {errors.notes && <p className="text-sm text-destructive">{errors.notes.message}</p>}
          </div>

          {serverError && <p className="text-sm text-destructive">{serverError}</p>}
          <div className="flex gap-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Saving..." : "Save Note"}
            </Button>
            <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
