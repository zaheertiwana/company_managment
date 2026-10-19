"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function WorkReportFilters({
  day,
  dateFrom,
  dateTo,
}: {
  day: string;
  dateFrom: string;
  dateTo: string;
}) {
  const router = useRouter();
  const [selectedDay, setSelectedDay] = useState(day);
  const [from, setFrom] = useState(dateFrom);
  const [to, setTo] = useState(dateTo);

  const apply = (params: { day?: string; date_from?: string; date_to?: string }) => {
    const query = new URLSearchParams();
    if (params.day) query.set("day", params.day);
    if (params.date_from) query.set("date_from", params.date_from);
    if (params.date_to) query.set("date_to", params.date_to);
    const qs = query.toString();
    router.push(qs ? `/dashboard/work-report?${qs}` : "/dashboard/work-report");
  };

  return (
    <div className="flex flex-col gap-4 rounded-md border border-border bg-card p-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="work-day">Single day</Label>
          <Input
            id="work-day"
            type="date"
            value={selectedDay}
            onChange={(e) => setSelectedDay(e.target.value)}
          />
          <p className="text-xs text-muted-foreground">Shows that day’s reports only.</p>
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="work-from">Date from</Label>
          <Input id="work-from" type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="work-to">Date to</Label>
          <Input id="work-to" type="date" value={to} onChange={(e) => setTo(e.target.value)} />
        </div>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          size="sm"
          onClick={() => {
            if (!selectedDay) return;
            setFrom("");
            setTo("");
            apply({ day: selectedDay });
          }}
          disabled={!selectedDay}
        >
          View day
        </Button>
        <Button
          type="button"
          size="sm"
          variant="secondary"
          onClick={() => {
            setSelectedDay("");
            apply({
              date_from: from || undefined,
              date_to: to || undefined,
            });
          }}
          disabled={!from && !to}
        >
          Apply date range
        </Button>
        <Button
          type="button"
          size="sm"
          variant="ghost"
          onClick={() => {
            setSelectedDay("");
            setFrom("");
            setTo("");
            apply({});
          }}
        >
          Clear filters
        </Button>
      </div>
    </div>
  );
}
