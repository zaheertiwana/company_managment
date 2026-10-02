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
  phone: z.string().optional(),
  designation: z.string().optional(),
  department_id: z.string().optional(),
  manager_id: z.string().optional(),
  skills: z.string().optional(),
  employment_status: z.enum(["ACTIVE", "ON_LEAVE", "INACTIVE", "TERMINATED"]),
  bio: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export function EditEmployeeForm({
  employee,
  departments,
  managers,
  onDone,
}: {
  employee: Employee;
  departments: Department[];
  managers: Employee[];
  onDone: () => void;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      full_name: employee.full_name,
      phone: employee.phone ?? "",
      designation: employee.designation ?? "",
      department_id: employee.department_id ?? "",
      manager_id: employee.manager_id ?? "",
      skills: employee.skills?.join(", ") ?? "",
      employment_status: employee.employment_status,
      bio: employee.bio ?? "",
    },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch(`/api/employees/${employee.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: values.full_name,
          phone: values.phone || null,
          designation: values.designation || null,
          department_id: values.department_id || null,
          manager_id: values.manager_id || null,
          skills: values.skills ? values.skills.split(",").map((s) => s.trim()).filter(Boolean) : null,
          employment_status: values.employment_status,
          bio: values.bio || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update employee";
        setServerError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }
      toast({ variant: "success", title: "Employee updated" });
      router.refresh();
      onDone();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Edit Employee</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="full_name">Full Name</Label>
              <Input id="full_name" {...register("full_name")} />
              {errors.full_name && <p className="text-sm text-destructive">{errors.full_name.message}</p>}
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="phone">Phone</Label>
              <Input id="phone" {...register("phone")} />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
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
                {managers
                  .filter((m) => m.id !== employee.id)
                  .map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.full_name}
                    </option>
                  ))}
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="employment_status">Status</Label>
              <select
                id="employment_status"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("employment_status")}
              >
                <option value="ACTIVE">Active</option>
                <option value="ON_LEAVE">On Leave</option>
                <option value="INACTIVE">Inactive</option>
                <option value="TERMINATED">Terminated</option>
              </select>
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="skills">Skills (comma-separated)</Label>
            <Input id="skills" {...register("skills")} />
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="bio">Bio</Label>
            <textarea
              id="bio"
              rows={3}
              className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              {...register("bio")}
            />
          </div>

          {serverError && <p className="text-sm text-destructive">{serverError}</p>}
          <div className="flex gap-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Saving..." : "Save Changes"}
            </Button>
            <Button type="button" variant="ghost" onClick={onDone}>
              Cancel
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
