"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { LogIn, LogOut } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast-provider";

export function CheckInOutButton({
  checkedIn,
  checkedOut,
  employeeId,
  onDone,
}: {
  checkedIn: boolean;
  checkedOut: boolean;
  /** When set (HR/Admin marking attendance for someone else), acts on that employee instead of the caller. */
  employeeId?: string;
  onDone?: () => void;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const action = checkedOut ? null : checkedIn ? "check-out" : "check-in";

  const handleClick = async () => {
    if (!action) return;
    setPending(true);
    setError(null);
    try {
      const url = employeeId ? `/api/attendance/${action}?employee_id=${employeeId}` : `/api/attendance/${action}`;
      const res = await fetch(url, { method: "POST" });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Something went wrong";
        setError(message);
        toast({ variant: "destructive", title: "Action failed", description: message });
        return;
      }
      toast({ variant: "success", title: action === "check-in" ? "Checked in" : "Checked out" });
      onDone?.();
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  if (checkedOut) {
    return <p className="text-sm text-muted-foreground">Attendance completed for today.</p>;
  }

  return (
    <div className="flex flex-col gap-2">
      <Button onClick={handleClick} disabled={pending} variant={checkedIn ? "destructive" : "default"}>
        {checkedIn ? <LogOut className="h-4 w-4" /> : <LogIn className="h-4 w-4" />}
        {pending ? "Working..." : checkedIn ? "Check Out" : "Check In"}
      </Button>
      {error && <p className="text-sm text-destructive">{error}</p>}
    </div>
  );
}
