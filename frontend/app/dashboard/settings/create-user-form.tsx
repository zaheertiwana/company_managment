"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import type { UserRole } from "@/types";

const schema = z.object({
  full_name: z.string().min(1, "Name is required"),
  email: z.string().email("Enter a valid email").optional().or(z.literal("")),
  password: z.string().min(8, "Password must be at least 8 characters"),
  role: z.enum(["ADMIN", "HR", "MANAGER", "EMPLOYEE", "INTERN"]),
});

type FormValues = z.infer<typeof schema>;

const ROLES: UserRole[] = ["ADMIN", "HR", "MANAGER", "EMPLOYEE", "INTERN"];

export function CreateUserForm() {
  const router = useRouter();
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [createdEmail, setCreatedEmail] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { role: "EMPLOYEE", email: "" },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/employees", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: values.full_name,
          password: values.password,
          role: values.role,
          email: values.email?.trim() || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to create user";
        setServerError(message);
        toast({ variant: "destructive", title: "Create failed", description: message });
        return;
      }
      setCreatedEmail(data.email);
      reset({ role: "EMPLOYEE", email: "", full_name: "", password: "" });
      setOpen(false);
      toast({ variant: "success", title: "User created", description: `Login: ${data.email}` });
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (!open) {
    return (
      <div className="flex flex-col items-start gap-2 px-6 pb-4">
        <Button type="button" size="sm" onClick={() => { setOpen(true); setCreatedEmail(null); }}>
          + Add User
        </Button>
        {createdEmail && (
          <p className="rounded-md border border-border bg-success px-3 py-2 text-sm text-success-foreground">
            User created. Login email: <span className="font-semibold">{createdEmail}</span>
          </p>
        )}
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4 border-b border-border px-6 py-4">
      <p className="text-sm text-muted-foreground">
        Creates a login account and employee profile. Leave email blank to auto-generate from the name.
      </p>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="settings_full_name">Full Name</Label>
          <Input id="settings_full_name" {...register("full_name")} />
          {errors.full_name && <p className="text-sm text-destructive">{errors.full_name.message}</p>}
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="settings_email">Login Email (optional)</Label>
          <Input id="settings_email" type="email" placeholder="name@company.com" {...register("email")} />
          {errors.email && <p className="text-sm text-destructive">{errors.email.message}</p>}
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="settings_password">Temporary Password</Label>
          <Input id="settings_password" type="password" {...register("password")} />
          {errors.password && <p className="text-sm text-destructive">{errors.password.message}</p>}
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="settings_role">Role</Label>
          <select
            id="settings_role"
            className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
            {...register("role")}
          >
            {ROLES.map((role) => (
              <option key={role} value={role}>
                {role}
              </option>
            ))}
          </select>
        </div>
      </div>
      {serverError && <p className="text-sm text-destructive">{serverError}</p>}
      <div className="flex gap-2">
        <Button type="submit" disabled={submitting}>
          {submitting ? "Creating..." : "Create User"}
        </Button>
        <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
