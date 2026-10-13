"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import { MultiEmployeeSelect } from "@/components/dashboard/multi-employee-select";
import type { Client, Employee } from "@/types";

const schema = z.object({
  name: z.string().min(1, "Name is required"),
  client_id: z.string().optional(),
  description: z.string().optional(),
  start_date: z.string().optional(),
  expected_end_date: z.string().optional(),
  priority: z.enum(["LOW", "MEDIUM", "HIGH", "URGENT"]),
  is_public: z.boolean().optional(),
});

type FormValues = z.infer<typeof schema>;

interface MilestoneRow {
  title: string;
  due_date: string;
}

function slugify(name: string): string {
  return name
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export function CreateProjectForm({
  clients,
  employees,
  lockManagerTo,
}: {
  clients: Client[];
  employees: Employee[];
  /** When set (a MANAGER creating their own project), they're recorded as the
   * project's manager behind the scenes — there's no manager picker in the form. */
  lockManagerTo?: string;
}) {
  const router = useRouter();
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [teamIds, setTeamIds] = useState<string[]>([]);
  const [milestones, setMilestones] = useState<MilestoneRow[]>([]);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { priority: "MEDIUM" } });

  const addFiles = (list: FileList | null) => {
    if (!list) return;
    setFiles((prev) => [...prev, ...Array.from(list)]);
  };

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const addMilestoneRow = () => {
    setMilestones((prev) => [...prev, { title: "", due_date: "" }]);
  };

  const updateMilestoneRow = (index: number, field: keyof MilestoneRow, value: string) => {
    setMilestones((prev) => prev.map((m, i) => (i === index ? { ...m, [field]: value } : m)));
  };

  const removeMilestoneRow = (index: number) => {
    setMilestones((prev) => prev.filter((_, i) => i !== index));
  };

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: values.name,
          slug: `${slugify(values.name)}-${Date.now().toString(36)}`,
          client_id: values.client_id || null,
          description: values.description || null,
          start_date: values.start_date || null,
          expected_end_date: values.expected_end_date || null,
          priority: values.priority,
          manager_id: lockManagerTo ?? null,
          is_public: values.is_public ?? false,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to create project";
        setServerError(message);
        toast({ variant: "destructive", title: "Create failed", description: message });
        return;
      }

      const warnings: string[] = [];

      for (const employeeId of teamIds) {
        const memberRes = await fetch(`/api/projects/${data.id}/members`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ employee_id: employeeId }),
        });
        if (!memberRes.ok) warnings.push("some team members couldn't be added");
      }

      for (const milestone of milestones) {
        if (!milestone.title.trim()) continue;
        const milestoneRes = await fetch("/api/milestones", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            project_id: data.id,
            title: milestone.title.trim(),
            due_date: milestone.due_date || null,
          }),
        });
        if (!milestoneRes.ok) warnings.push("some milestones couldn't be added");
      }

      let uploadFailed = false;
      for (const file of files) {
        const formData = new FormData();
        formData.append("entity_type", "project");
        formData.append("entity_id", data.id);
        formData.append("is_public", String(values.is_public ?? false));
        formData.append("file", file);
        const uploadRes = await fetch("/api/documents/upload", { method: "POST", body: formData });
        if (!uploadRes.ok) {
          uploadFailed = true;
          const uploadData = await uploadRes.json().catch(() => null);
          const message = typeof uploadData?.detail === "string" ? uploadData.detail : "unknown error";
          setServerError(`Project created, but "${file.name}" failed to upload: ${message}`);
          toast({ variant: "destructive", title: `"${file.name}" failed to upload`, description: message });
        }
      }

      if (!uploadFailed) {
        if (warnings.length > 0) {
          toast({ variant: "destructive", title: "Project created with issues", description: [...new Set(warnings)].join("; ") });
        } else {
          toast({ variant: "success", title: "Project created" });
        }
      }
      reset({ priority: "MEDIUM" });
      setFiles([]);
      setTeamIds([]);
      setMilestones([]);
      setOpen(false);
      router.push(`/dashboard/projects/${data.id}`);
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (!open) {
    return (
      <Button onClick={() => setOpen(true)} size="sm" className="self-start">
        + New Project
      </Button>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New Project</CardTitle>
      </CardHeader>
      <CardContent>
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

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1.5">
              <Label>Team (employees working on this project)</Label>
              <MultiEmployeeSelect employees={employees} selected={teamIds} onChange={setTeamIds} />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="start_date">Start Date</Label>
                <Input id="start_date" type="date" {...register("start_date")} />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="expected_end_date">Expected End</Label>
                <Input id="expected_end_date" type="date" {...register("expected_end_date")} />
              </div>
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
            </div>
          </div>

          <div className="flex flex-col gap-1.5">
            <Label htmlFor="project-files">Photos / Videos (optional)</Label>
            <Input
              id="project-files"
              ref={fileInputRef}
              type="file"
              accept="image/*,video/*"
              multiple
              onChange={(e) => {
                addFiles(e.target.files);
                if (fileInputRef.current) fileInputRef.current.value = "";
              }}
            />
            {files.length > 0 && (
              <ul className="flex flex-col gap-1">
                {files.map((file, i) => (
                  <li key={`${file.name}-${i}`} className="flex items-center justify-between rounded-md border border-border px-3 py-1.5 text-sm">
                    <span className="truncate">{file.name}</span>
                    <button
                      type="button"
                      onClick={() => removeFile(i)}
                      className="shrink-0 text-muted-foreground hover:text-destructive"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between">
              <Label>Milestones (optional)</Label>
              <Button type="button" size="sm" variant="ghost" onClick={addMilestoneRow}>
                + Add Milestone
              </Button>
            </div>
            {milestones.length > 0 && (
              <ul className="flex flex-col gap-2">
                {milestones.map((m, i) => (
                  <li key={i} className="flex items-center gap-2">
                    <Input
                      placeholder={`Step ${i + 1} title`}
                      value={m.title}
                      onChange={(e) => updateMilestoneRow(i, "title", e.target.value)}
                      className="flex-1"
                    />
                    <Input
                      type="date"
                      value={m.due_date}
                      onChange={(e) => updateMilestoneRow(i, "due_date", e.target.value)}
                      className="w-40"
                    />
                    <button
                      type="button"
                      onClick={() => removeMilestoneRow(i)}
                      className="shrink-0 text-muted-foreground hover:text-destructive"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" {...register("is_public")} />
            Show on public portfolio
          </label>

          {serverError && <p className="text-sm text-destructive">{serverError}</p>}
          <div className="flex gap-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creating..." : "Create Project"}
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
