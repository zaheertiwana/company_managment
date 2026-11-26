"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { Employee } from "@/types";

export type WorkReportMode = "day" | "month";

function todayIso() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

function currentMonthValue() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}`;
}

export function WorkReportFilters({
  mode,
  day,
  month,
  employeeId,
  employees,
}: {
  mode: WorkReportMode;
  day: string;
  month: string;
  employeeId: string;
  employees: Employee[];
}) {
  const router = useRouter();
  const [selectedMode, setSelectedMode] = useState<WorkReportMode>(mode);
  const [selectedDay, setSelectedDay] = useState(day || todayIso());
  const [selectedMonth, setSelectedMonth] = useState(month || currentMonthValue());
  const [selectedEmployee, setSelectedEmployee] = useState(employeeId || "all");

  const apply = () => {
    const query = new URLSearchParams();
    query.set("mode", selectedMode);
    if (selectedMode === "day") {
      query.set("day", selectedDay || todayIso());
    } else {
      query.set("month", selectedMonth || currentMonthValue());
    }
    if (selectedEmployee && selectedEmployee !== "all") {
      query.set("employee_id", selectedEmployee);
    }
    router.push(`/dashboard/work-report?${query.toString()}`);
  };

  const activeEmployees = employees
    .filter((e) => e.employment_status === "ACTIVE" && !e.is_super_admin)
    .sort((a, b) => a.full_name.localeCompare(b.full_name));

  return (
    <div className="flex flex-col gap-4 rounded-md border border-border bg-card p-4">
      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          size="sm"
          variant={selectedMode === "day" ? "default" : "outline"}
          onClick={() => setSelectedMode("day")}
        >
          By day
        </Button>
        <Button
          type="button"
          size="sm"
          variant={selectedMode === "month" ? "default" : "outline"}
          onClick={() => setSelectedMode("month")}
        >
          By month
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {selectedMode === "day" ? (
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="work-day">Day</Label>
            <Input
              id="work-day"
              type="date"
              value={selectedDay}
              onChange={(e) => setSelectedDay(e.target.value)}
            />
          </div>
        ) : (
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="work-month">Month</Label>
            <Input
              id="work-month"
              type="month"
              value={selectedMonth}
              onChange={(e) => setSelectedMonth(e.target.value)}
            />
          </div>
        )}

        <div className="flex flex-col gap-1.5">
          <Label htmlFor="work-employee">Employee</Label>
          <select
            id="work-employee"
            value={selectedEmployee}
            onChange={(e) => setSelectedEmployee(e.target.value)}
            className="flex h-10 w-full rounded-md border border-border bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
          >
            <option value="all">All</option>
            {activeEmployees.map((emp) => (
              <option key={emp.id} value={emp.id}>
                {emp.full_name} ({emp.employee_code})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <Button type="button" size="sm" onClick={apply}>
          View report
        </Button>
      </div>
    </div>
  );
}
