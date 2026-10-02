"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { useToast } from "@/components/ui/toast-provider";
import type { UserRole } from "@/types";

const ROLES: UserRole[] = ["ADMIN", "HR", "MANAGER", "EMPLOYEE", "INTERN"];

export function RoleSelect({ userId, currentRole }: { userId: string; currentRole: UserRole }) {
  const router = useRouter();
  const { toast } = useToast();
  const [role, setRole] = useState<UserRole>(currentRole);
  const [pending, setPending] = useState(false);

  const handleChange = async (newRole: UserRole) => {
    const previous = role;
    setRole(newRole);
    setPending(true);
    try {
      const res = await fetch(`/api/users/${userId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role: newRole }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        setRole(previous);
        toast({
          variant: "destructive",
          title: "Role change failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to change role",
        });
        return;
      }
      toast({ variant: "success", title: "Role updated" });
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <select
      className="flex h-9 rounded-md border border-border bg-background px-2 text-sm"
      value={role}
      disabled={pending}
      onChange={(e) => handleChange(e.target.value as UserRole)}
    >
      {ROLES.map((r) => (
        <option key={r} value={r}>
          {r}
        </option>
      ))}
    </select>
  );
}

export function ActiveToggle({ userId, isActive }: { userId: string; isActive: boolean }) {
  const router = useRouter();
  const { toast } = useToast();
  const [active, setActive] = useState(isActive);
  const [pending, setPending] = useState(false);

  const toggle = async () => {
    const next = !active;
    setPending(true);
    try {
      const res = await fetch(`/api/users/${userId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: next }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        toast({
          variant: "destructive",
          title: "Status change failed",
          description: typeof data?.detail === "string" ? data.detail : "Failed to change status",
        });
        return;
      }
      setActive(next);
      toast({ variant: "success", title: next ? "User activated" : "User deactivated" });
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <button
      onClick={toggle}
      disabled={pending}
      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
        active ? "bg-success text-success-foreground" : "bg-secondary text-secondary-foreground"
      }`}
    >
      {active ? "Active" : "Inactive"}
    </button>
  );
}
