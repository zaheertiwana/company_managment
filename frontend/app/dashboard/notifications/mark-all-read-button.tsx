"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";

export function MarkAllReadButton() {
  const router = useRouter();
  const [pending, setPending] = useState(false);

  const markAllRead = async () => {
    setPending(true);
    try {
      await fetch("/api/notifications/read-all", { method: "PUT" });
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <Button variant="outline" size="sm" onClick={markAllRead} disabled={pending}>
      {pending ? "Marking..." : "Mark all read"}
    </Button>
  );
}
