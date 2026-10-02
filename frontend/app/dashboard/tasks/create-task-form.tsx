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
  project_id: z.string().min(1, "Select a project"),
  title: z.string().min(1, "Title is required"),
  description: z.string().optional(),
  priority: z.enum(["LOW", "MEDIUM", "HIGH", "URGENT"]),
  start_date: z.string().optional(),
  due_date: z.string().optional(),
  estimated_hours: z.coerce.number().optional(),
});

type FormValues = z.infer<typeof schema>;

export function CreateTaskForm({ projects, employees }: { projects: Project[]; employees: Employee[] }) {
  const router = useRouter();
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [assigneeIds, setAssigneeIds] = useState<string[]>([]);
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { priority: "MEDIUM" } });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/tasks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: values.project_id,
          title: values.title,
          description: values.description || null,
          assignee_ids: assigneeIds,
          priority: values.priority,
          start_date: values.start_date || null,
          due_date: values.due_date || null,
          estimated_hours: values.estimated_hours || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to create task";
        setServerError(message);
        toast({ variant: "destructive", title: "Create failed", description: message });
        return;
      }
      toast({ variant: "success", title: "Task created" });
      reset({ priority: "MEDIUM" });
      setAssigneeIds([]);
      setOpen(false);
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (!open) {
    return (
      <Button onClick={() => setOpen(true)} size="sm" className="self-start">
        + Assign Task
      </Button>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Assign Task</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="project_id">Project</Label>
              <select
                id="project_id"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("project_id")}
              >
                <option value="">Select a project</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
              {errors.project_id && <p className="text-sm text-destructive">{errors.project_id.message}</p>}
            </div>
            <div className="flex flex-col gap-1.5">
              <Label>Assignees (optional, pick any number)</Label>
              <MultiEmployeeSelect employees={employees} selected={assigneeIds} onChange={setAssigneeIds} />
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="title">Title</Label>
            <Input id="title" {...register("title")} />
            {errors.title && <p className="text-sm text-destructive">{errors.title.message}</p>}
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="description">Description</Label>
            <textarea
              id="description"
              rows={2}
              className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              {...register("description")}
            />
          </div>

          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="priority">Priority</Label>
              <select
                id="priority"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("priority")}
              >
                <option value="LOW">Low</option>
                <option value="MEDIUM">Medium</option>
                <option value="HIGH">High</option>
                <option value="URGENT">Urgent</option>
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="start_date">Start Date</Label>
              <Input id="start_date" type="date" {...register("start_date")} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="due_date">Due Date</Label>
              <Input id="due_date" type="date" {...register("due_date")} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="estimated_hours">Est. Hours</Label>
              <Input id="estimated_hours" type="number" step="0.5" {...register("estimated_hours")} />
            </div>
          </div>

          {serverError && <p className="text-sm text-destructive">{serverError}</p>}
          <div className="flex gap-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Assigning..." : "Assign Task"}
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
