"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Pencil } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast-provider";
import type { DailyWorkUpdate } from "@/types";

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
  workDate,
  canEdit,
}: {
  entry: DailyWorkUpdate;
  employeeName: string;
  employeeDesignation: string | null | undefined;
  workDate: string;
  canEdit: boolean;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [description, setDescription] = useState(entry.description);
  const [date, setDate] = useState(entry.work_date);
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
          work_date: date,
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
          rows={3}
          className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
        />
        <Input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="max-w-xs" />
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
          <span className="text-xs text-muted-foreground">{workDate}</span>
          <span className="text-xs text-muted-foreground">{timeAgo(entry.created_at)}</span>
          {canEdit && (
            <Button variant="ghost" size="icon" className="h-6 w-6" onClick={() => setEditing(true)}>
              <Pencil className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>
      </div>
      <p className="text-sm">{entry.description}</p>
    </li>
  );
}
