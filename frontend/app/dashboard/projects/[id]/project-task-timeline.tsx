"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import { MultiEmployeeSelect } from "@/components/dashboard/multi-employee-select";
import type { Employee, Milestone, Task, TaskStatus } from "@/types";

const STATUS_VARIANT: Record<TaskStatus, "success" | "secondary" | "warning" | "destructive" | "outline"> = {
  TODO: "outline",
  IN_PROGRESS: "warning",
  REVIEW: "secondary",
  BLOCKED: "destructive",
  COMPLETED: "success",
  CANCELLED: "secondary",
};

function formatRange(start: string | null, due: string | null): string {
  if (!start && !due) return "No dates set";
  if (start && due) return `${new Date(start).toLocaleDateString()} – ${new Date(due).toLocaleDateString()}`;
  if (start) return `Starts ${new Date(start).toLocaleDateString()}`;
  return `Due ${new Date(due as string).toLocaleDateString()}`;
}

const schema = z.object({
  title: z.string().min(1, "Title is required"),
  start_date: z.string().optional(),
  due_date: z.string().optional(),
  priority: z.enum(["LOW", "MEDIUM", "HIGH", "URGENT"]),
  milestone_id: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

function AddTimelineItemForm({
  projectId,
  employees,
  milestones,
  onDone,
}: {
  projectId: string;
  employees: Employee[];
  milestones: Milestone[];
  onDone: () => void;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [assigneeIds, setAssigneeIds] = useState<string[]>([]);
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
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
          project_id: projectId,
          title: values.title,
          assignee_ids: assigneeIds,
          milestone_id: values.milestone_id || null,
          priority: values.priority,
          start_date: values.start_date || null,
          due_date: values.due_date || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to add timeline item";
        setServerError(message);
        toast({ variant: "destructive", title: "Add failed", description: message });
        return;
      }
      toast({ variant: "success", title: "Added to timeline" });
      router.refresh();
      onDone();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3 rounded-md border border-border p-3">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="timeline-title">What (e.g. "Week 1: Requirements")</Label>
          <Input id="timeline-title" {...register("title")} />
          {errors.title && <p className="text-sm text-destructive">{errors.title.message}</p>}
        </div>
        <div className="flex flex-col gap-1.5">
          <Label>Who's working on it</Label>
          <MultiEmployeeSelect employees={employees} selected={assigneeIds} onChange={setAssigneeIds} />
        </div>
      </div>
      {milestones.length > 0 && (
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="timeline-milestone">Milestone (optional)</Label>
          <select
            id="timeline-milestone"
            className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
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
        </div>
      )}
      <div className="grid grid-cols-3 gap-3">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="timeline-start">Start</Label>
          <Input id="timeline-start" type="date" {...register("start_date")} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="timeline-due">Due</Label>
          <Input id="timeline-due" type="date" {...register("due_date")} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="timeline-priority">Priority</Label>
          <select
            id="timeline-priority"
            className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
            {...register("priority")}
          >
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="URGENT">Urgent</option>
          </select>
        </div>
      </div>
      {serverError && <p className="text-sm text-destructive">{serverError}</p>}
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={submitting}>
          {submitting ? "Adding..." : "Add"}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export function ProjectTaskTimeline({
  projectId,
  tasks,
  employees,
  employeeById,
  milestones,
  canEdit,
}: {
  projectId: string;
  tasks: Task[];
  employees: Employee[];
  employeeById: Map<string, Employee>;
  milestones: Milestone[];
  canEdit: boolean;
}) {
  const [adding, setAdding] = useState(false);
  const milestoneById = new Map(milestones.map((m) => [m.id, m]));

  // Scheduled tasks first (earliest start/due date first), unscheduled ones at the end.
  const sorted = [...tasks].sort((a, b) => {
    const aDate = a.start_date ?? a.due_date;
    const bDate = b.start_date ?? b.due_date;
    if (!aDate && !bDate) return 0;
    if (!aDate) return 1;
    if (!bDate) return -1;
    return aDate.localeCompare(bDate);
  });

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Timeline</CardTitle>
          {canEdit && !adding && (
            <Button size="sm" onClick={() => setAdding(true)}>
              + Add to Timeline
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {adding && (
          <AddTimelineItemForm
            projectId={projectId}
            employees={employees}
            milestones={milestones}
            onDone={() => setAdding(false)}
          />
        )}
        {sorted.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No tasks yet. Add tasks with start/due dates to build out the project timeline.
          </p>
        ) : (
          <ul className="flex flex-col gap-4 border-l border-border pl-4">
            {sorted.map((task) => {
              const assignees = task.assignee_ids
                .map((id) => employeeById.get(id)?.full_name)
                .filter(Boolean) as string[];
              const milestone = task.milestone_id ? milestoneById.get(task.milestone_id) : undefined;
              return (
                <li key={task.id}>
                  <Link href={`/dashboard/tasks/${task.id}`} className="text-sm font-medium hover:underline">
                    {task.title}
                  </Link>
                  <div className="mt-0.5 flex flex-wrap items-center gap-2">
                    <span className="text-xs text-muted-foreground">
                      {formatRange(task.start_date, task.due_date)}
                    </span>
                    <Badge variant={STATUS_VARIANT[task.status]}>{task.status.replace("_", " ")}</Badge>
                    {milestone && (
                      <Badge variant="outline">
                        Step {milestone.sequence}: {milestone.title}
                      </Badge>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {assignees.length > 0 ? assignees.join(", ") : "Unassigned"}
                  </p>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
