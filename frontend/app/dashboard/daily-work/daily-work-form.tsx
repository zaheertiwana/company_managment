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
  work_date: z.string().min(1, "Date is required"),
  description: z.string().min(1, "Describe the work you did"),
});

type FormValues = z.infer<typeof schema>;

function todayLocalIso() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

export function DailyWorkForm() {
  const router = useRouter();
  const { toast } = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      work_date: todayLocalIso(),
    },
  });

  const onSubmit = async (values: FormValues) => {
    setServerError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/daily-work", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          work_date: values.work_date,
          description: values.description,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to submit daily work";
        setServerError(message);
        toast({ variant: "destructive", title: "Submit failed", description: message });
        return;
      }

      toast({ variant: "success", title: "Daily work submitted" });
      reset({ work_date: values.work_date, description: "" });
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
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="description">Work Description</Label>
            <textarea
              id="description"
              rows={4}
              className="flex w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              {...register("description")}
            />
            {errors.description && <p className="text-sm text-destructive">{errors.description.message}</p>}
          </div>

          <div className="flex max-w-xs flex-col gap-1.5">
            <Label htmlFor="work_date">Date</Label>
            <Input id="work_date" type="date" {...register("work_date")} />
            {errors.work_date && <p className="text-sm text-destructive">{errors.work_date.message}</p>}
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
