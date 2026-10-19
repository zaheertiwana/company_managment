"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Pencil, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast-provider";

export function EmailEdit({ userId, email }: { userId: string; email: string }) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState(email);
  const [pending, setPending] = useState(false);

  const cancel = () => {
    setValue(email);
    setEditing(false);
  };

  const save = async () => {
    const next = value.trim().toLowerCase();
    if (!next || next === email.toLowerCase()) {
      cancel();
      return;
    }
    setPending(true);
    try {
      const res = await fetch(`/api/users/${userId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: next }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        toast({
          variant: "destructive",
          title: "Email update failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to update email",
        });
        return;
      }
      toast({ variant: "success", title: "Email updated" });
      setEditing(false);
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  if (!editing) {
    return (
      <div className="flex items-center gap-1.5">
        <span>{email}</span>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="h-7 w-7"
          onClick={() => setEditing(true)}
          aria-label="Edit email"
        >
          <Pencil className="h-3.5 w-3.5" />
        </Button>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-1.5">
      <Input
        type="email"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        className="h-8 min-w-[14rem] text-sm"
        disabled={pending}
        autoFocus
        onKeyDown={(e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            void save();
          }
          if (e.key === "Escape") cancel();
        }}
      />
      <Button type="button" size="icon" className="h-7 w-7" onClick={save} disabled={pending} aria-label="Save email">
        <Check className="h-3.5 w-3.5" />
      </Button>
      <Button type="button" variant="ghost" size="icon" className="h-7 w-7" onClick={cancel} disabled={pending} aria-label="Cancel">
        <X className="h-3.5 w-3.5" />
      </Button>
    </div>
  );
}
