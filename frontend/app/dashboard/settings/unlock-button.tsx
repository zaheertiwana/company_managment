"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { LockOpen } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast-provider";

export function UnlockButton({ userId }: { userId: string }) {
  const router = useRouter();
  const { toast } = useToast();
  const [pending, setPending] = useState(false);

  const unlock = async () => {
    setPending(true);
    try {
      const res = await fetch(`/api/users/${userId}/unlock`, { method: "PUT" });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        toast({
          variant: "destructive",
          title: "Unlock failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to unlock account",
        });
        return;
      }
      toast({ variant: "success", title: "Account unlocked" });
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <Button variant="outline" size="sm" onClick={unlock} disabled={pending}>
      <LockOpen className="h-3.5 w-3.5" />
      {pending ? "Unlocking..." : "Unlock"}
    </Button>
  );
}
