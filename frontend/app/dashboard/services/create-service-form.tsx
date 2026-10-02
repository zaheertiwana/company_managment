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

const schema = z.object({
  name: z.string().min(1, "Name is required"),
  category: z.enum(["AI", "AUTOMATION", "DEVELOPMENT", "DESIGN", "MARKETING", "CONSULTING"]),
  description: z.string().optional(),
  technologies: z.string().optional(),
  pricing: z.string().optional(),
  is_public: z.boolean().optional(),
});

type FormValues = z.infer<typeof schema>;

function slugify(name: string): string {
  return name
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export function CreateServiceForm() {
  const router = useRouter();
  const { toast } = useToast();
  const [open, setOpen] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({ resolver: zodResolver(schema), defaultValues: { category: "DEVELOPMENT" } });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/services", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: values.name,
          slug: `${slugify(values.name)}-${Date.now().toString(36)}`,
          category: values.category,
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
        const message = typeof data?.detail === "string" ? data.detail : "Failed to create service";
        setServerError(message);
        toast({ variant: "destructive", title: "Create failed", description: message });
        return;
      }
      toast({ variant: "success", title: "Service created" });
      reset({ category: "DEVELOPMENT" });
      setOpen(false);
      router.refresh();
    } finally {
      setSubmitting(false);
    }
  };

  if (!open) {
    return (
      <Button onClick={() => setOpen(true)} size="sm" className="self-start">
        + New Service
      </Button>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New Service</CardTitle>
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
              <Label htmlFor="category">Category</Label>
              <select
                id="category"
                className="flex h-10 w-full rounded-md border border-border bg-background px-3 text-sm"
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
              <Label htmlFor="technologies">Technologies (comma-separated)</Label>
              <Input id="technologies" placeholder="Next.js, FastAPI, Postgres" {...register("technologies")} />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="pricing">Pricing</Label>
              <Input id="pricing" type="number" step="0.01" {...register("pricing")} />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" {...register("is_public")} />
            Show on public website
          </label>

          {serverError && <p className="text-sm text-destructive">{serverError}</p>}
          <div className="flex gap-2">
            <Button type="submit" disabled={submitting}>
              {submitting ? "Creating..." : "Create Service"}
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
