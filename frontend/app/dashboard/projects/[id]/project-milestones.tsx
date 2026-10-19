"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Pencil, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import type { Milestone, MilestoneStatus } from "@/types";

const STATUS_VARIANT: Record<MilestoneStatus, "success" | "warning" | "outline"> = {
  NOT_STARTED: "outline",
  IN_PROGRESS: "warning",
  COMPLETED: "success",
};

const STATUS_OPTIONS: MilestoneStatus[] = ["NOT_STARTED", "IN_PROGRESS", "COMPLETED"];

const schema = z.object({
  title: z.string().min(1, "Title is required"),
  description: z.string().optional(),
  due_date: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

function MilestoneForm({
  projectId,
  milestone,
  onDone,
}: {
  projectId: string;
  milestone?: Milestone;
  onDone: () => void;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      title: milestone?.title ?? "",
      description: milestone?.description ?? "",
      due_date: milestone?.due_date ?? "",
    },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const url = milestone ? `/api/milestones/${milestone.id}` : "/api/milestones";
      const body = milestone
        ? { title: values.title, description: values.description || null, due_date: values.due_date || null }
        : {
            project_id: projectId,
            title: values.title,
            description: values.description || null,
            due_date: values.due_date || null,
          };
      const res = await fetch(url, {
        method: milestone ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to save milestone";
        setServerError(message);
        toast({ variant: "destructive", title: "Save failed", description: message });
        return;
      }
      toast({ variant: "success", title: milestone ? "Milestone updated" : "Milestone added" });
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
          <Label htmlFor="milestone-title">Title (e.g. &quot;Design approved&quot;)</Label>
          <Input id="milestone-title" {...register("title")} />
          {errors.title && <p className="text-sm text-destructive">{errors.title.message}</p>}
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="milestone-due">Due Date</Label>
          <Input id="milestone-due" type="date" {...register("due_date")} />
        </div>
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="milestone-description">Description</Label>
        <textarea
          id="milestone-description"
          rows={2}
          className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
          {...register("description")}
        />
      </div>
      {serverError && <p className="text-sm text-destructive">{serverError}</p>}
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={submitting}>
          {submitting ? "Saving..." : milestone ? "Save Changes" : "Add Milestone"}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

function MilestoneRow({ milestone, canEdit }: { milestone: Milestone; canEdit: boolean }) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [pendingStatus, setPendingStatus] = useState(false);
  const [pendingProgress, setPendingProgress] = useState(false);
  const [progressDraft, setProgressDraft] = useState(String(milestone.progress_percentage));

  const patchMilestone = async (body: Record<string, unknown>, successTitle: string) => {
    const res = await fetch(`/api/milestones/${milestone.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      toast({
        variant: "destructive",
        title: "Update failed",
        description: typeof data?.detail === "string" ? data.detail : "Failed to update milestone",
      });
      return false;
    }
    toast({ variant: "success", title: successTitle });
    router.refresh();
    return true;
  };

  const handleStatusChange = async (status: MilestoneStatus) => {
    setPendingStatus(true);
    try {
      await patchMilestone({ status }, "Milestone status updated");
    } finally {
      setPendingStatus(false);
    }
  };

  const handleProgressSave = async () => {
    const value = Number(progressDraft);
    if (!Number.isFinite(value) || value < 0 || value > 100) {
      toast({ variant: "destructive", title: "Progress must be between 0 and 100" });
      setProgressDraft(String(milestone.progress_percentage));
      return;
    }
    if (value === milestone.progress_percentage) return;
    setPendingProgress(true);
    try {
      const ok = await patchMilestone({ progress_percentage: Math.round(value) }, "Milestone progress updated");
      if (!ok) setProgressDraft(String(milestone.progress_percentage));
    } finally {
      setPendingProgress(false);
    }
  };

  const handleDelete = async () => {
    setDeleting(true);
    try {
      const res = await fetch(`/api/milestones/${milestone.id}`, { method: "DELETE" });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        toast({
          variant: "destructive",
          title: "Delete failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to delete milestone",
        });
        return;
      }
      toast({ variant: "success", title: "Milestone deleted" });
      router.refresh();
    } finally {
      setDeleting(false);
      setConfirmingDelete(false);
    }
  };

  if (editing) {
    return (
      <MilestoneForm projectId={milestone.project_id} milestone={milestone} onDone={() => setEditing(false)} />
    );
  }

  return (
    <li className="flex flex-col gap-2 rounded-md border border-border p-3">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-muted-foreground">Step {milestone.sequence}</span>
            <span className="text-sm font-medium">{milestone.title}</span>
            <Badge variant={STATUS_VARIANT[milestone.status]}>{milestone.status.replace("_", " ")}</Badge>
          </div>
          {milestone.description && <p className="mt-1 text-sm text-muted-foreground">{milestone.description}</p>}
        </div>
        {canEdit && (
          <div className="flex shrink-0 gap-1">
            <Button variant="ghost" size="icon" onClick={() => setEditing(true)}>
              <Pencil className="h-3.5 w-3.5" />
            </Button>
            <Button variant="ghost" size="icon" onClick={() => setConfirmingDelete(true)}>
              <Trash2 className="h-3.5 w-3.5 text-destructive" />
            </Button>
          </div>
        )}
      </div>

      <div className="flex items-center gap-2">
        <div className="h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-muted">
          <div className="h-full bg-primary" style={{ width: `${milestone.progress_percentage}%` }} />
        </div>
        <span className="shrink-0 text-xs text-muted-foreground">{milestone.progress_percentage}%</span>
      </div>

      {canEdit && (
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex flex-col gap-1">
            <Label className="text-xs text-muted-foreground">Status</Label>
            <select
              className="flex h-9 rounded-md border border-border bg-background px-2 text-sm"
              value={milestone.status}
              disabled={pendingStatus}
              onChange={(e) => handleStatusChange(e.target.value as MilestoneStatus)}
            >
              {STATUS_OPTIONS.map((status) => (
                <option key={status} value={status}>
                  {status.replace("_", " ")}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-1">
            <Label className="text-xs text-muted-foreground">Progress %</Label>
            <div className="flex items-center gap-2">
              <Input
                type="number"
                min={0}
                max={100}
                className="h-9 w-20"
                value={progressDraft}
                disabled={pendingProgress}
                onChange={(e) => setProgressDraft(e.target.value)}
                onBlur={handleProgressSave}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    void handleProgressSave();
                  }
                }}
              />
            </div>
          </div>
        </div>
      )}

      {milestone.task_count > 0 && (
        <p className="text-xs text-muted-foreground">
          Tasks {milestone.completed_task_count}/{milestone.task_count}
        </p>
      )}
      {milestone.due_date && (
        <p className="text-xs text-muted-foreground">Due {new Date(milestone.due_date).toLocaleDateString()}</p>
      )}
      <ConfirmDialog
        open={confirmingDelete}
        title="Delete this milestone?"
        message="Tasks under it will be kept but unlinked from this milestone."
        confirmLabel="Delete"
        destructive
        pending={deleting}
        onConfirm={handleDelete}
        onCancel={() => setConfirmingDelete(false)}
      />
    </li>
  );
}

export function ProjectMilestones({
  projectId,
  milestones,
  canEdit,
}: {
  projectId: string;
  milestones: Milestone[];
  canEdit: boolean;
}) {
  const [adding, setAdding] = useState(false);
  const sorted = [...milestones].sort((a, b) => a.sequence - b.sequence);
  const overallPct =
    sorted.length > 0
      ? Math.round(sorted.reduce((sum, m) => sum + m.progress_percentage, 0) / sorted.length)
      : 0;

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Milestones</CardTitle>
          {canEdit && !adding && (
            <Button size="sm" onClick={() => setAdding(true)}>
              + Add Milestone
            </Button>
          )}
        </div>
        {sorted.length > 0 && (
          <div className="mt-2 flex items-center gap-2">
            <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
              <div className="h-full bg-primary" style={{ width: `${overallPct}%` }} />
            </div>
            <span className="shrink-0 text-xs text-muted-foreground">{overallPct}% project progress</span>
          </div>
        )}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {adding && <MilestoneForm projectId={projectId} onDone={() => setAdding(false)} />}
        {sorted.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No milestones yet. Break the project into checkpoints — mark each as In Progress or Completed
            to track project progress.
          </p>
        ) : (
          <ul className="flex flex-col gap-3">
            {sorted.map((m) => (
              <MilestoneRow
                key={`${m.id}-${m.status}-${m.progress_percentage}`}
                milestone={m}
                canEdit={canEdit}
              />
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
