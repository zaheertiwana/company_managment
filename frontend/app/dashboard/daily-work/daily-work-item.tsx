"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Pencil } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast-provider";
import type { DailyWorkStatus, DailyWorkUpdate } from "@/types";

const STATUS_VARIANT: Record<DailyWorkStatus, "success" | "secondary" | "warning" | "destructive"> = {
  COMPLETED: "success",
  IN_PROGRESS: "warning",
  BLOCKED: "destructive",
};

function timeAgo(iso: string) {
  const diffMs = Date.now() - new Date(iso).getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return new Date(iso).toLocaleDateString();
}

export function DailyWorkItem({
  entry,
  employeeName,
  employeeDesignation,
  projectName,
  taskTitle,
  canEdit,
}: {
  entry: DailyWorkUpdate;
  employeeName: string;
  employeeDesignation: string | null | undefined;
  projectName: string | undefined;
  taskTitle: string | undefined;
  canEdit: boolean;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [description, setDescription] = useState(entry.description);
  const [hours, setHours] = useState(String(entry.hours_worked));
  const [entryStatus, setEntryStatus] = useState<DailyWorkStatus>(entry.status);
  const [progress, setProgress] = useState(entry.progress_percentage != null ? String(entry.progress_percentage) : "");
  const [blockers, setBlockers] = useState(entry.blockers ?? "");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch(`/api/daily-work/${entry.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          description,
          hours_worked: Number(hours),
          status: entryStatus,
          progress_percentage: progress ? Number(progress) : null,
          blockers: blockers || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update entry";
        setError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }
      setEditing(false);
      toast({ variant: "success", title: "Daily work entry updated" });
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (editing) {
    return (
      <li className="flex flex-col gap-2 py-4">
        <div className="flex items-center justify-between">
          <span className="font-medium">{employeeName}</span>
        </div>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={2}
          className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
        />
        <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
          <Input type="number" step="0.5" value={hours} onChange={(e) => setHours(e.target.value)} placeholder="Hours" />
          <select
            value={entryStatus}
            onChange={(e) => setEntryStatus(e.target.value as DailyWorkStatus)}
            className="flex h-10 w-full rounded-md border border-border bg-background px-2 text-sm"
          >
            <option value="IN_PROGRESS">In Progress</option>
            <option value="COMPLETED">Completed</option>
            <option value="BLOCKED">Blocked</option>
          </select>
          <Input type="number" value={progress} onChange={(e) => setProgress(e.target.value)} placeholder="Progress %" />
          <Input value={blockers} onChange={(e) => setBlockers(e.target.value)} placeholder="Blockers" />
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
      </li>
    );
  }

  return (
    <li className="flex flex-col gap-1 py-4">
      <div className="flex items-center justify-between">
        <div>
          <span className="font-medium">{employeeName}</span>
          {employeeDesignation && <span className="ml-2 text-sm text-muted-foreground">{employeeDesignation}</span>}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted-foreground">{timeAgo(entry.created_at)}</span>
          {canEdit && (
            <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => setEditing(true)}>
              <Pencil className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>
      </div>
      <p className="text-sm">{entry.description}</p>
      <div className="flex flex-wrap items-center gap-2 pt-1">
        {projectName && <Badge variant="outline">{projectName}</Badge>}
        {taskTitle && <Badge variant="outline">{taskTitle}</Badge>}
        <Badge variant={STATUS_VARIANT[entry.status]}>{entry.status.replace("_", " ")}</Badge>
        <span className="text-xs text-muted-foreground">{entry.hours_worked}h</span>
        {entry.progress_percentage !== null && (
          <span className="text-xs text-muted-foreground">{entry.progress_percentage}%</span>
        )}
      </div>
      {entry.blockers && <p className="text-sm text-destructive">Blocked: {entry.blockers}</p>}
    </li>
  );
}
