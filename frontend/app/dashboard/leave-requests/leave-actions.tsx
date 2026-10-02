"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Check, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast-provider";

export function ReviewButtons({ leaveId }: { leaveId: string }) {
  const router = useRouter();
  const { toast } = useToast();
  const [pending, setPending] = useState(false);

  const decide = async (approve: boolean) => {
    setPending(true);
    try {
      const res = await fetch(`/api/leave-requests/${leaveId}/review`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approve }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        toast({
          variant: "destructive",
          title: "Review failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to review request",
        });
        return;
      }
      toast({ variant: "success", title: approve ? "Leave request approved" : "Leave request rejected" });
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="flex gap-2">
      <Button size="sm" variant="outline" disabled={pending} onClick={() => decide(true)}>
        <Check className="h-4 w-4" /> Approve
      </Button>
      <Button size="sm" variant="destructive" disabled={pending} onClick={() => decide(false)}>
        <X className="h-4 w-4" /> Reject
      </Button>
    </div>
  );
}

export function CancelButton({ leaveId }: { leaveId: string }) {
  const router = useRouter();
  const { toast } = useToast();
  const [pending, setPending] = useState(false);

  const cancel = async () => {
    setPending(true);
    try {
      const res = await fetch(`/api/leave-requests/${leaveId}/cancel`, { method: "PUT" });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        toast({
          variant: "destructive",
          title: "Cancel failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to cancel request",
        });
        return;
      }
      toast({ variant: "success", title: "Leave request cancelled" });
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <Button size="sm" variant="ghost" disabled={pending} onClick={cancel}>
      Cancel
    </Button>
  );
}
