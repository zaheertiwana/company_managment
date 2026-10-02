"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import { MultiEmployeeSelect } from "@/components/dashboard/multi-employee-select";
import type { Employee, Milestone, Task } from "@/types";

const schema = z.object({
  title: z.string().min(1, "Title is required"),
  description: z.string().optional(),
  priority: z.enum(["LOW", "MEDIUM", "HIGH", "URGENT"]),
  start_date: z.string().optional(),
  due_date: z.string().optional(),
  estimated_hours: z.string().optional(),
  milestone_id: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export function EditTaskForm({
  task,
  employees,
  milestones,
  onDone,
}: {
  task: Task;
  employees: Employee[];
  milestones: Milestone[];
  onDone: () => void;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [assigneeIds, setAssigneeIds] = useState<string[]>(task.assignee_ids);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      title: task.title,
      description: task.description ?? "",
      priority: task.priority,
      start_date: task.start_date ?? "",
      due_date: task.due_date ?? "",
      estimated_hours: task.estimated_hours != null ? String(task.estimated_hours) : "",
      milestone_id: task.milestone_id ?? "",
    },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch(`/api/tasks/${task.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: values.title,
          description: values.description || null,
          assignee_ids: assigneeIds,
          milestone_id: values.milestone_id || null,
          priority: values.priority,
          start_date: values.start_date || null,
          due_date: values.due_date || null,
          estimated_hours: values.estimated_hours ? Number(values.estimated_hours) : null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update task";
        setServerError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }
      toast({ variant: "success", title: "Task updated" });
      router.refresh();
      onDone();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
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
        <div className="flex flex-col gap-1.5 sm:col-span-2">
          <Label>Assignees</Label>
          <MultiEmployeeSelect employees={employees} selected={assigneeIds} onChange={setAssigneeIds} />
        </div>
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
          <Label htmlFor="estimated_hours">Est. Hours</Label>
          <Input id="estimated_hours" type="number" step="0.5" {...register("estimated_hours")} />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="start_date">Start Date</Label>
          <Input id="start_date" type="date" {...register("start_date")} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="due_date">Due Date</Label>
          <Input id="due_date" type="date" {...register("due_date")} />
        </div>
      </div>

      {milestones.length > 0 && (
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="milestone_id">Milestone</Label>
          <select
            id="milestone_id"
            className="flex h-10 w-full max-w-xs rounded-md border border-border bg-background px-3 text-sm"
            {...register("milestone_id")}
          >
            <option value="">No milestone</option>
            {[...milestones]
              .sort((a, b) => a.sequence - b.sequence)
              .map((m) => (
                <option key={m.id} value={m.id}>
                  Step {m.sequence}: {m.title}
                </option>
              ))}
          </select>
          <p className="text-xs text-muted-foreground">
            Milestones must be completed in order — this task's status can't move off "To Do" until any
            earlier milestone in the project is done.
          </p>
        </div>
      )}

      {serverError && <p className="text-sm text-destructive">{serverError}</p>}
      <div className="flex gap-2">
        <Button type="submit" disabled={submitting}>
          {submitting ? "Saving..." : "Save Changes"}
        </Button>
        <Button type="button" variant="ghost" onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
