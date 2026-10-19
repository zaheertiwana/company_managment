"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Pencil, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useToast } from "@/components/ui/toast-provider";
import type { Department } from "@/types";

export function DepartmentRow({ department }: { department: Department }) {
  const router = useRouter();
  const { toast } = useToast();
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(department.name);
  const [description, setDescription] = useState(department.description ?? "");
  const [pending, setPending] = useState(false);

  const cancel = () => {
    setName(department.name);
    setDescription(department.description ?? "");
    setEditing(false);
  };

  const save = async () => {
    const nextName = name.trim();
    if (!nextName) {
      toast({ variant: "destructive", title: "Name is required" });
      return;
    }
    const nextDescription = description.trim() || null;
    if (nextName === department.name && nextDescription === (department.description ?? null)) {
      cancel();
      return;
    }
    setPending(true);
    try {
      const res = await fetch(`/api/departments/${department.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: nextName, description: nextDescription }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        toast({
          variant: "destructive",
          title: "Update failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to update department",
        });
        return;
      }
      toast({ variant: "success", title: "Department updated" });
      setEditing(false);
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  if (!editing) {
    return (
      <li className="flex items-start justify-between gap-3 rounded-md border border-border px-3 py-2">
        <div className="min-w-0">
          <p className="font-medium">{department.name}</p>
          {department.description && (
            <p className="text-sm text-muted-foreground">{department.description}</p>
          )}
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="h-8 w-8 shrink-0"
          onClick={() => setEditing(true)}
          aria-label={`Edit ${department.name}`}
        >
          <Pencil className="h-3.5 w-3.5" />
        </Button>
      </li>
    );
  }

  return (
    <li className="flex flex-col gap-2 rounded-md border border-border px-3 py-3 sm:flex-row sm:items-end">
      <div className="flex flex-1 flex-col gap-1.5">
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Name"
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
      </div>
      <div className="flex flex-1 flex-col gap-1.5">
        <Input
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Description (optional)"
          disabled={pending}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              void save();
            }
            if (e.key === "Escape") cancel();
          }}
        />
      </div>
      <div className="flex gap-1">
        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="h-8 w-8"
          onClick={() => void save()}
          disabled={pending}
          aria-label="Save"
        >
          <Check className="h-4 w-4" />
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="h-8 w-8"
          onClick={cancel}
          disabled={pending}
          aria-label="Cancel"
        >
          <X className="h-4 w-4" />
        </Button>
      </div>
    </li>
  );
}
