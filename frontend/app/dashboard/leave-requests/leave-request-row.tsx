"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Pencil } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast-provider";
import type { LeaveRequest, LeaveStatus, LeaveType } from "@/types";

import { CancelButton, ReviewButtons } from "./leave-actions";

const STATUS_VARIANT: Record<LeaveStatus, "success" | "secondary" | "warning" | "destructive"> = {
  PENDING: "warning",
  APPROVED: "success",
  REJECTED: "destructive",
  CANCELLED: "secondary",
};

export function LeaveRequestRow({
  request,
  employeeName,
  canReview,
  isOwn,
}: {
  request: LeaveRequest;
  employeeName: string | null;
  canReview: boolean;
  isOwn: boolean;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [leaveType, setLeaveType] = useState<LeaveType>(request.leave_type);
  const [startDate, setStartDate] = useState(request.start_date);
  const [endDate, setEndDate] = useState(request.end_date);
  const [reason, setReason] = useState(request.reason ?? "");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canEdit = isOwn && request.status === "PENDING";

  const save = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch(`/api/leave-requests/${request.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          leave_type: leaveType,
          start_date: startDate,
          end_date: endDate,
          reason: reason || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update request";
        setError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }
      setEditing(false);
      toast({ variant: "success", title: "Leave request updated" });
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (editing) {
    return (
      <tr>
        {canReview && <td className="px-6 py-3 font-medium">{employeeName}</td>}
        <td className="px-6 py-3">
          <select
            value={leaveType}
            onChange={(e) => setLeaveType(e.target.value as LeaveType)}
            className="h-9 rounded-md border border-border bg-background px-2 text-sm"
          >
            <option value="CASUAL">Casual</option>
            <option value="SICK">Sick</option>
            <option value="ANNUAL">Annual</option>
            <option value="UNPAID">Unpaid</option>
            <option value="OTHER">Other</option>
          </select>
        </td>
        <td className="px-6 py-3">
          <div className="flex items-center gap-1">
            <Input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="h-9" />
            <Input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="h-9" />
          </div>
        </td>
        <td className="px-6 py-3">
          <Input value={reason} onChange={(e) => setReason(e.target.value)} className="h-9" />
        </td>
        <td className="px-6 py-3">
          <Badge variant={STATUS_VARIANT[request.status]}>{request.status}</Badge>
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
      {canReview && <td className="px-6 py-3 font-medium">{employeeName}</td>}
      <td className="px-6 py-3 text-muted-foreground">{request.leave_type}</td>
      <td className="px-6 py-3 text-muted-foreground">
        {new Date(request.start_date).toLocaleDateString()} – {new Date(request.end_date).toLocaleDateString()}
      </td>
      <td className="px-6 py-3 text-muted-foreground">{request.reason ?? "—"}</td>
      <td className="px-6 py-3">
        <Badge variant={STATUS_VARIANT[request.status]}>{request.status}</Badge>
      </td>
      <td className="px-6 py-3">
        <div className="flex items-center gap-2">
          {request.status === "PENDING" && canReview && <ReviewButtons leaveId={request.id} />}
          {canEdit && (
            <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => setEditing(true)}>
              <Pencil className="h-3.5 w-3.5" />
            </Button>
          )}
          {request.status === "PENDING" && isOwn && <CancelButton leaveId={request.id} />}
        </div>
      </td>
    </tr>
  );
}
