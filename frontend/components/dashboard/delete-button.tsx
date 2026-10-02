"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { useToast } from "@/components/ui/toast-provider";

export function DeleteButton({
  url,
  confirmMessage,
  redirectTo,
  label = "Delete",
}: {
  /** API route to DELETE, e.g. `/api/employees/${id}` */
  url: string;
  confirmMessage: string;
  /** Where to send the user after a successful delete (e.g. back to the list page). */
  redirectTo?: string;
  label?: string;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleConfirm = async () => {
    setPending(true);
    setError(null);
    try {
      const res = await fetch(url, { method: "DELETE" });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        const message = typeof data?.detail === "string" ? data.detail : "Failed to delete";
        setError(message);
        toast({ variant: "destructive", title: "Delete failed", description: message });
        return;
      }
      setConfirmOpen(false);
      toast({ variant: "success", title: "Deleted", description: `${label} removed successfully.` });
      if (redirectTo) {
        router.push(redirectTo);
      }
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="flex flex-col items-end gap-1">
      <Button variant="destructive" size="sm" onClick={() => setConfirmOpen(true)} disabled={pending}>
        <Trash2 className="h-4 w-4" />
        {pending ? "Deleting..." : label}
      </Button>
      {error && <p className="text-sm text-destructive">{error}</p>}
      <ConfirmDialog
        open={confirmOpen}
        title="Confirm delete"
        message={confirmMessage}
        confirmLabel="Delete"
        destructive
        pending={pending}
        onConfirm={handleConfirm}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  );
}
