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
import type { Employee, Project, Task } from "@/types";

const schema = z.object({
  employee_id: z.string().optional(),
  project_id: z.string().min(1, "Select a project"),
  task_id: z.string().optional(),
  work_date: z.string().min(1, "Date is required"),
  description: z.string().min(1, "Describe the work you did"),
  hours_worked: z.coerce.number().min(0.1, "Enter hours worked").max(24),
  status: z.enum(["IN_PROGRESS", "COMPLETED", "BLOCKED"]),
  progress_percentage: z.coerce.number().min(0).max(100).optional(),
  blockers: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export function DailyWorkForm({
  projects,
  tasks,
  employees,
  allowSelf = true,
}: {
  projects: Project[];
  tasks: Task[];
  /** When provided (ADMIN/HR), shows an employee picker to log work on their behalf. */
  employees?: Employee[];
  /** False for the Super Admin account — it doesn't do assignable work, so it must
   * pick a real employee rather than defaulting to logging work for itself. */
  allowSelf?: boolean;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [file, setFile] = useState<File | null>(null);

  const formSchema = allowSelf
    ? schema
    : schema.extend({ employee_id: z.string().min(1, "Select an employee") });

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(formSchema),
    defaultValues: {
      work_date: new Date().toISOString().slice(0, 10),
      status: "IN_PROGRESS",
    },
  });

  const selectedProject = watch("project_id");
  const projectTasks = tasks.filter((t) => t.project_id === selectedProject);

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/daily-work", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...values,
          task_id: values.task_id || null,
          employee_id: values.employee_id || null,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to submit daily work";
        setServerError(message);
        toast({ variant: "destructive", title: "Submit failed", description: message });
        return;
      }

      if (file) {
        const formData = new FormData();
        formData.append("entity_type", "daily_work_update");
        formData.append("entity_id", data.id);
        formData.append("is_public", "false");
        formData.append("file", file);
        await fetch("/api/documents/upload", { method: "POST", body: formData });
      }

      toast({ variant: "success", title: "Daily work submitted" });
      reset({ work_date: values.work_date, status: "IN_PROGRESS" });
      setFile(null);
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Submit Daily Work</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
          {employees && employees.length > 0 && (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="employee_id">Employee</Label>
              <select
                id="employee_id"
                className="flex h-10 w-full max-w-xs rounded-md border border-border bg-background px-3 text-sm"
                {...register("employee_id")}
              >
                <option value="">{allowSelf ? "Myself" : "Select an employee"}</option>
                {employees.filter((e) => !e.is_super_admin).map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.full_name}
                  </option>
                ))}
              </select>
              {errors.employee_id && <p className="text-sm text-destructive">{errors.employee_id.message}</p>}
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="project_id">Project</Label>
              <select
                id="project_id"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("project_id")}
              >
                <option value="">Select a project</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
              {errors.project_id && <p className="text-sm text-destructive">{errors.project_id.message}</p>}
            </div>

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="task_id">Task (optional)</Label>
              <select
                id="task_id"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("task_id")}
              >
                <option value="">No specific task</option>
                {projectTasks.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="description">Work Description</Label>
            <textarea
              id="description"
              rows={3}
              className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              {...register("description")}
            />
            {errors.description && <p className="text-sm text-destructive">{errors.description.message}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="work_date">Date</Label>
              <Input id="work_date" type="date" {...register("work_date")} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="hours_worked">Hours</Label>
              <Input id="hours_worked" type="number" step="0.5" {...register("hours_worked")} />
              {errors.hours_worked && <p className="text-sm text-destructive">{errors.hours_worked.message}</p>}
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="status">Status</Label>
              <select
                id="status"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
                {...register("status")}
              >
                <option value="IN_PROGRESS">In Progress</option>
                <option value="COMPLETED">Completed</option>
                <option value="BLOCKED">Blocked</option>
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="progress_percentage">Progress %</Label>
              <Input id="progress_percentage" type="number" min={0} max={100} {...register("progress_percentage")} />
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="blockers">Blockers (optional)</Label>
            <Input id="blockers" {...register("blockers")} />
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="attachment">Attachment (optional)</Label>
            <input
              id="attachment"
              type="file"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="text-sm"
            />
          </div>

          {serverError && <p className="text-sm text-destructive">{serverError}</p>}
          <Button type="submit" disabled={submitting} className="self-start">
            {submitting ? "Submitting..." : "Submit"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
