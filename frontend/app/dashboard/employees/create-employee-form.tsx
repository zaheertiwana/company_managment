"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import type { Department, Employee } from "@/types";

const schema = z.object({
  full_name: z.string().min(1, "Name is required"),
  password: z.string().min(8, "Password must be at least 8 characters"),
  role: z.enum(["ADMIN", "HR", "MANAGER", "EMPLOYEE", "INTERN"]),
  designation: z.string().optional(),
  phone: z.string().optional(),
  department_id: z.string().optional(),
  manager_id: z.string().optional(),
  joining_date: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export function CreateEmployeeForm({ departments, managers }: { departments: Department[]; managers: Employee[] }) {
  const router = useRouter();
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [createdEmail, setCreatedEmail] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { role: "EMPLOYEE" } });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/employees", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...values,
          designation: values.designation || null,
          phone: values.phone || null,
          department_id: values.department_id || null,
          manager_id: values.manager_id || null,
          joining_date: values.joining_date || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to create employee";
        setServerError(message);
        toast({ variant: "destructive", title: "Create failed", description: message });
        return;
      }
      setCreatedEmail(data.email);
      reset({ role: "EMPLOYEE" });
      setOpen(false);
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (!open) {
    return (
      <div className="flex flex-col items-start gap-2">
        <Button onClick={() => { setOpen(true); setCreatedEmail(null); }} size="sm">
          + New Employee
        </Button>
        {createdEmail && (
          <p className="rounded-md border border-border bg-success px-3 py-2 text-sm text-success-foreground">
            Employee created. Login email: <span className="font-semibold">{createdEmail}</span>
          </p>
        )}
      </div>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New Employee</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
          <p className="text-sm text-muted-foreground">
            Login email is generated automatically from the first name (e.g. "Aqib" → aqib@{"{"}your
            domain{"}"}, with a number appended if it's already taken).
          </p>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="full_name">Full Name</Label>
              <Input id="full_name" {...register("full_name")} />
              {errors.full_name && <p className="text-sm text-destructive">{errors.full_name.message}</p>}
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="password">Temporary Password</Label>
              <Input id="password" type="password" {...register("password")} />
              {errors.password && <p className="text-sm text-destructive">{errors.password.message}</p>}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="role">Role</Label>
              <select
                id="role"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("role")}
              >
                <option value="ADMIN">Admin</option>
                <option value="HR">HR</option>
                <option value="MANAGER">Manager</option>
                <option value="EMPLOYEE">Employee</option>
                <option value="INTERN">Intern</option>
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="designation">Designation</Label>
              <Input id="designation" {...register("designation")} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="department_id">Department</Label>
              <select
                id="department_id"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("department_id")}
              >
                <option value="">None</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="manager_id">Manager</Label>
              <select
                id="manager_id"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("manager_id")}
              >
                <option value="">None</option>
                {managers.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.full_name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="phone">Phone</Label>
              <Input id="phone" {...register("phone")} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="joining_date">Joining Date</Label>
              <Input id="joining_date" type="date" {...register("joining_date")} />
            </div>
          </div>

          {serverError && <p className="text-sm text-destructive">{serverError}</p>}
          <div className="flex gap-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creating..." : "Create Employee"}
            </Button>
            <Button type="button" variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
