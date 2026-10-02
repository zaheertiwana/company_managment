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
import type { Service } from "@/types";

const schema = z.object({
  name: z.string().min(1, "Name is required"),
  category: z.enum(["AI", "AUTOMATION", "DEVELOPMENT", "DESIGN", "MARKETING", "CONSULTING"]),
  status: z.enum(["ACTIVE", "INACTIVE"]),
  description: z.string().optional(),
  technologies: z.string().optional(),
  pricing: z.string().optional(),
  is_public: z.boolean().optional(),
});

type FormValues = z.infer<typeof schema>;

export function EditServiceForm({ service, onDone }: { service: Service; onDone: () => void }) {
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
      name: service.name,
      category: service.category,
      status: service.status,
      description: service.description ?? "",
      technologies: service.technologies?.join(", ") ?? "",
      pricing: service.pricing != null ? String(service.pricing) : "",
      is_public: service.is_public,
    },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch(`/api/services/${service.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: values.name,
          category: values.category,
          status: values.status,
          description: values.description || null,
          technologies: values.technologies
            ? values.technologies.split(",").map((t) => t.trim()).filter(Boolean)
            : null,
          pricing: values.pricing ? Number(values.pricing) : null,
          is_public: values.is_public ?? false,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to update service";
        setServerError(message);
        toast({ variant: "destructive", title: "Update failed", description: message });
        return;
      }
      toast({ variant: "success", title: "Service updated" });
      router.refresh();
      onDone();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
      <div className="flex flex-col gap-1.5">
        <Label htmlFor={`name-${service.id}`}>Name</Label>
        <Input id={`name-${service.id}`} {...register("name")} />
        {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor={`category-${service.id}`}>Category</Label>
          <select
            id={`category-${service.id}`}
            className="flex h-9 w-full rounded-md border border-border bg-background px-2 text-sm"
            {...register("category")}
          >
            <option value="AI">AI</option>
            <option value="AUTOMATION">Automation</option>
            <option value="DEVELOPMENT">Development</option>
            <option value="DESIGN">Design</option>
            <option value="MARKETING">Marketing</option>
            <option value="CONSULTING">Consulting</option>
          </select>
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor={`status-${service.id}`}>Status</Label>
          <select
            id={`status-${service.id}`}
            className="flex h-9 w-full rounded-md border border-border bg-background px-2 text-sm"
            {...register("status")}
          >
            <option value="ACTIVE">Active</option>
            <option value="INACTIVE">Inactive</option>
          </select>
        </div>
      </div>

      <div className="flex flex-col gap-1.5">
        <Label htmlFor={`description-${service.id}`}>Description</Label>
        <textarea
          id={`description-${service.id}`}
          rows={2}
          className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
          {...register("description")}
        />
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor={`technologies-${service.id}`}>Technologies</Label>
          <Input id={`technologies-${service.id}`} {...register("technologies")} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor={`pricing-${service.id}`}>Pricing</Label>
          <Input id={`pricing-${service.id}`} type="number" step="0.01" {...register("pricing")} />
        </div>
      </div>

      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" {...register("is_public")} />
        Show on public website
      </label>

      {serverError && <p className="text-sm text-destructive">{serverError}</p>}
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={submitting}>
          {submitting ? "Saving..." : "Save"}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
