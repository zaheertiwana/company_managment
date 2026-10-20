"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Pencil } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast-provider";
import {
  businessDateTimeInputToIso,
  formatBusinessDate,
  formatBusinessTime,
  toBusinessDateTimeInput,
} from "@/lib/datetime";
import type { Attendance, AttendanceStatus } from "@/types";

const STATUS_VARIANT: Record<AttendanceStatus, "success" | "secondary" | "warning" | "destructive"> = {
  PRESENT: "success",
  LATE: "warning",
  HALF_DAY: "secondary",
  ABSENT: "destructive",
  LEAVE: "secondary",
};

function formatDuration(minutes: number | null) {
  if (minutes === null) return "—";
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}

export function AttendanceRow({
  record,
  employeeName,
  canEdit,
  showAdminMetrics = false,
}: {
  record: Attendance;
  employeeName: string;
  canEdit: boolean;
  showAdminMetrics?: boolean;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [checkIn, setCheckIn] = useState(toBusinessDateTimeInput(record.check_in_time));
  const [checkOut, setCheckOut] = useState(toBusinessDateTimeInput(record.check_out_time));
  const [recordStatus, setRecordStatus] = useState<AttendanceStatus>(record.status);
  const [notes, setNotes] = useState(record.notes ?? "");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch(`/api/attendance/${record.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          check_in_time: checkIn ? businessDateTimeInputToIso(checkIn) : null,
          check_out_time: checkOut ? businessDateTimeInputToIso(checkOut) : null,
          status: recordStatus,
          notes: notes || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update record";
        setError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }
      setEditing(false);
      toast({ variant: "success", title: "Attendance record updated" });
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (editing) {
    return (
      <tr>
        <td className="px-6 py-3 font-medium">{employeeName}</td>
        <td className="px-6 py-3 text-muted-foreground">{formatBusinessDate(record.work_date)}</td>
        <td className="px-6 py-3">
          <input
            type="datetime-local"
            value={checkIn}
            onChange={(e) => setCheckIn(e.target.value)}
            className="h-9 rounded-md border border-border bg-background px-2 text-sm"
          />
        </td>
        <td className="px-6 py-3">
          <input
            type="datetime-local"
            value={checkOut}
            onChange={(e) => setCheckOut(e.target.value)}
            className="h-9 rounded-md border border-border bg-background px-2 text-sm"
          />
        </td>
        <td className="px-6 py-3 text-muted-foreground">{formatDuration(record.total_minutes)}</td>
        {showAdminMetrics && (
          <>
            <td className="px-6 py-3 text-muted-foreground">{formatDuration(record.late_minutes ?? null)}</td>
            <td className="px-6 py-3 text-muted-foreground">{formatDuration(record.skipped_minutes ?? null)}</td>
          </>
        )}
        <td className="px-6 py-3">
          <select
            value={recordStatus}
            onChange={(e) => setRecordStatus(e.target.value as AttendanceStatus)}
            className="h-9 rounded-md border border-border bg-background px-2 text-sm"
          >
            <option value="PRESENT">Present</option>
            <option value="LATE">Late</option>
            <option value="HALF_DAY">Half Day</option>
            <option value="ABSENT">Absent</option>
            <option value="LEAVE">Leave</option>
          </select>
        </td>
        <td className="px-6 py-3">
          <div className="flex flex-col gap-1">
            <div className="flex gap-2">
              <Button size="sm" onClick={save} disabled={submitting}>
                {submitting ? "Saving..." : "Save"}
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
                Cancel
              </Button>
            </div>
            {error && <p className="text-sm text-destructive">{error}</p>}
          </div>
        </td>
      </tr>
    );
  }

  return (
    <tr>
      <td className="px-6 py-3 font-medium">{employeeName}</td>
      <td className="px-6 py-3 text-muted-foreground">{formatBusinessDate(record.work_date)}</td>
      <td className="px-6 py-3 text-muted-foreground">{formatBusinessTime(record.check_in_time)}</td>
      <td className="px-6 py-3 text-muted-foreground">{formatBusinessTime(record.check_out_time)}</td>
      <td className="px-6 py-3 text-muted-foreground">{formatDuration(record.total_minutes)}</td>
      {showAdminMetrics && (
        <>
          <td className="px-6 py-3 text-muted-foreground">{formatDuration(record.late_minutes ?? null)}</td>
          <td className="px-6 py-3 text-muted-foreground">{formatDuration(record.skipped_minutes ?? null)}</td>
        </>
      )}
      <td className="px-6 py-3">
        <Badge variant={STATUS_VARIANT[record.status]}>{record.status.replace("_", " ")}</Badge>
      </td>
      <td className="px-6 py-3">
        {canEdit && (
          <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => setEditing(true)}>
            <Pencil className="h-3.5 w-3.5" />
          </Button>
        )}
      </td>
    </tr>
  );
}
