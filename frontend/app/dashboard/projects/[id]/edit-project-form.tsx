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
import { MultiEmployeeSelect } from "@/components/dashboard/multi-employee-select";
import type { Client, Employee, Project, ProjectMember } from "@/types";

const schema = z.object({
  name: z.string().min(1, "Name is required"),
  client_id: z.string().optional(),
  description: z.string().optional(),
  project_type: z.string().optional(),
  start_date: z.string().optional(),
  expected_end_date: z.string().optional(),
  actual_end_date: z.string().optional(),
  budget: z.string().optional(),
  priority: z.enum(["LOW", "MEDIUM", "HIGH", "URGENT"]),
  status: z.enum(["UPCOMING", "PLANNING", "IN_PROGRESS", "ON_HOLD", "COMPLETED", "CANCELLED"]),
  technologies: z.string().optional(),
  requirements: z.string().optional(),
  notes: z.string().optional(),
  is_public: z.boolean().optional(),
});

type FormValues = z.infer<typeof schema>;

export function EditProjectForm({
  project,
  clients,
  employees,
  members,
  onDone,
}: {
  project: Project;
  clients: Client[];
  employees: Employee[];
  members: ProjectMember[];
  onDone: () => void;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [teamIds, setTeamIds] = useState<string[]>(members.map((m) => m.employee_id));

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: project.name,
      client_id: project.client_id ?? "",
      description: project.description ?? "",
      project_type: project.project_type ?? "",
      start_date: project.start_date ?? "",
      expected_end_date: project.expected_end_date ?? "",
      actual_end_date: project.actual_end_date ?? "",
      budget: project.budget != null ? String(project.budget) : "",
      priority: project.priority,
      status: project.status,
      technologies: project.technologies?.join(", ") ?? "",
      requirements: project.requirements ?? "",
      notes: project.notes ?? "",
      is_public: project.is_public,
    },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch(`/api/projects/${project.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: values.name,
          client_id: values.client_id || null,
          description: values.description || null,
          project_type: values.project_type || null,
          start_date: values.start_date || null,
          expected_end_date: values.expected_end_date || null,
          actual_end_date: values.actual_end_date || null,
          budget: values.budget ? Number(values.budget) : null,
          priority: values.priority,
          status: values.status,
          technologies: values.technologies
            ? values.technologies.split(",").map((t) => t.trim()).filter(Boolean)
            : null,
          requirements: values.requirements || null,
          notes: values.notes || null,
          is_public: values.is_public ?? false,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update project";
        setServerError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }

      const currentIds = members.map((m) => m.employee_id);
      const toAdd = teamIds.filter((id) => !currentIds.includes(id));
      const toRemove = members.filter((m) => !teamIds.includes(m.employee_id));

      let teamChangeFailed = false;
      for (const employeeId of toAdd) {
        const addRes = await fetch(`/api/projects/${project.id}/members`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ employee_id: employeeId }),
        });
        if (!addRes.ok) teamChangeFailed = true;
      }
      for (const member of toRemove) {
        const removeRes = await fetch(`/api/projects/${project.id}/members/${member.id}`, {
          method: "DELETE",
        });
        if (!removeRes.ok) teamChangeFailed = true;
      }

      toast(
        teamChangeFailed
          ? { variant: "destructive", title: "Project updated, but some team changes failed" }
          : { variant: "success", title: "Project updated" }
      );
      router.refresh();
      onDone();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="name">Name</Label>
          <Input id="name" {...register("name")} />
          {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="client_id">Client</Label>
          <select
            id="client_id"
            className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
            {...register("client_id")}
          >
            <option value="">No client</option>
            {clients.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex flex-col gap-1.5">
        <Label htmlFor="description">Description</Label>
        <textarea
          id="description"
          rows={2}
          className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
          {...register("description")}
        />
      </div>

      <div className="flex flex-col gap-1.5">
        <Label>Team (employees working on this project)</Label>
        <MultiEmployeeSelect employees={employees} selected={teamIds} onChange={setTeamIds} />
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="start_date">Start Date</Label>
          <Input id="start_date" type="date" {...register("start_date")} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="expected_end_date">Expected End</Label>
          <Input id="expected_end_date" type="date" {...register("expected_end_date")} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="actual_end_date">Actual End</Label>
          <Input id="actual_end_date" type="date" {...register("actual_end_date")} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="budget">Budget</Label>
          <Input id="budget" type="number" step="0.01" {...register("budget")} />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="priority">Priority</Label>
          <select
            id="priority"
            className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
            {...register("priority")}
          >
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="URGENT">Urgent</option>
          </select>
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="status">Status</Label>
          <select
            id="status"
            className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
            {...register("status")}
          >
            <option value="UPCOMING">Upcoming</option>
            <option value="PLANNING">Planning</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="ON_HOLD">On Hold</option>
            <option value="COMPLETED">Completed</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
        </div>
      </div>

      <div className="flex flex-col gap-1.5">
        <Label htmlFor="technologies">Technologies (comma-separated)</Label>
        <Input id="technologies" {...register("technologies")} />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="requirements">Requirements</Label>
          <textarea
            id="requirements"
            rows={2}
            className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
            {...register("requirements")}
          />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="notes">Notes</Label>
          <textarea
            id="notes"
            rows={2}
            className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
            {...register("notes")}
          />
        </div>
      </div>

      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" {...register("is_public")} />
        Show on public portfolio
      </label>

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
  );
}
