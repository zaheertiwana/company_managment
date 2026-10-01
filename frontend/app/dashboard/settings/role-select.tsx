"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import type { UserRole } from "@/types";

const ROLES: UserRole[] = ["ADMIN", "HR", "MANAGER", "EMPLOYEE", "INTERN"];

export function RoleSelect({ userId, currentRole }: { userId: string; currentRole: UserRole }) {
  const router = useRouter();
  const [pending, setPending] = useState(false);

  const handleChange = async (role: UserRole) => {
    setPending(true);
    try {
      await fetch(`/api/users/${userId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role }),
      });
      router.refresh();
    } finally {
      setPending(false);
    }
  };

  return (
    <select
      className="flex h-9 rounded-md border border-border bg-background px-2 text-sm"
      defaultValue={currentRole}
      disabled={pending}
      onChange={(e) => handleChange(e.target.value as UserRole)}
    >
      {ROLES.map((role) => (
        <option key={role} value={role}>
          {role}
        </option>
      ))}
    </select>
  );
}

export function ActiveToggle({ userId, isActive }: { userId: string; isActive: boolean }) {
  const router = useRouter();
  const [pending, setPending] = useState(false);

  const toggle = async () => {
    setPending(true);
    try {
      await fetch(`/api/users/${userId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: !isActive }),
      });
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
        isActive ? "bg-success text-success-foreground" : "bg-secondary text-secondary-foreground"
      }`}
    >
      {isActive ? "Active" : "Inactive"}
    </button>
  );
}
