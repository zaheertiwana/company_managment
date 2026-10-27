"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Download } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useToast } from "@/components/ui/toast-provider";
import type { Employee, MonthlyAttendanceReport } from "@/types";

function currentMonthValue() {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}`;
}

function formatShortBy(minutes: number) {
  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;
  return `${hours}h ${mins}m`;
}

export function MonthlyAttendanceReportPanel({ employees }: { employees: Employee[] }) {
  const { toast } = useToast();
  const [monthValue, setMonthValue] = useState(currentMonthValue);
  const [employeeId, setEmployeeId] = useState("all");
  const [report, setReport] = useState<MonthlyAttendanceReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);

  const queryString = useMemo(() => {
    const [year, month] = monthValue.split("-");
    const params = new URLSearchParams({ year, month });
    if (employeeId !== "all") params.set("employee_id", employeeId);
    return params.toString();
  }, [monthValue, employeeId]);

  const loadReport = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`/api/reports/attendance/monthly?${queryString}`);
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        const message = typeof data?.detail === "string" ? data.detail : "Failed to load report";
        toast({ variant: "destructive", title: "Report failed", description: message });
        setReport(null);
        return;
      }
      setReport(data as MonthlyAttendanceReport);
    } finally {
      setLoading(false);
    }
  }, [queryString, toast]);

  useEffect(() => {
    void loadReport();
  }, [loadReport]);

  const exportExcel = async () => {
    setExporting(true);
    try {
      const res = await fetch(`/api/reports/attendance/monthly/export?${queryString}`);
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        const message = typeof data?.detail === "string" ? data.detail : "Export failed";
        toast({ variant: "destructive", title: "Export failed", description: message });
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `attendance-${monthValue}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
      toast({ variant: "success", title: "Excel downloaded" });
    } finally {
      setExporting(false);
    }
  };

  const activeEmployees = employees
    .filter((e) => e.employment_status === "ACTIVE" && !e.is_super_admin)
    .sort((a, b) => a.full_name.localeCompare(b.full_name));

  return (
    <Card>
      <CardHeader className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <CardTitle>Monthly Attendance</CardTitle>
        <Button variant="outline" size="sm" onClick={exportExcel} disabled={exporting || loading}>
          <Download className="h-4 w-4" />
          {exporting ? "Exporting..." : "Export Excel"}
        </Button>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="attendance-month">Month</Label>
            <Input
              id="attendance-month"
              type="month"
              value={monthValue}
              onChange={(e) => setMonthValue(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="attendance-employee">Employee</Label>
            <select
              id="attendance-employee"
              value={employeeId}
              onChange={(e) => setEmployeeId(e.target.value)}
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

        <p className="text-xs text-muted-foreground">
          Presents = Present + Late + Half Day. Short by is the sum of minutes short of the 7-hour
          shift for days with check-out.
        </p>

        <div className="overflow-x-auto rounded-md border border-border">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-4 py-3 font-medium">Employee</th>
                <th className="px-4 py-3 font-medium">Code</th>
                <th className="px-4 py-3 font-medium">Presents</th>
                <th className="px-4 py-3 font-medium">Absents</th>
                <th className="px-4 py-3 font-medium">Short By</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {loading && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-muted-foreground">
                    Loading…
                  </td>
                </tr>
              )}
              {!loading && report?.rows.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-muted-foreground">
                    No employees for this selection.
                  </td>
                </tr>
              )}
              {!loading &&
                report?.rows.map((row) => (
                  <tr key={row.employee_id}>
                    <td className="px-4 py-3 font-medium">{row.full_name}</td>
                    <td className="px-4 py-3 text-muted-foreground">{row.employee_code}</td>
                    <td className="px-4 py-3">{row.presents}</td>
                    <td className="px-4 py-3">{row.absents}</td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {formatShortBy(row.short_by_minutes)}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
