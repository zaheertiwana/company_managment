"use client";

import { useEffect, useState } from "react";

import { CheckInOutButton } from "@/components/dashboard/checkin-button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Attendance, Employee } from "@/types";

export function MarkAttendanceForEmployee({ employees }: { employees: Employee[] }) {
  const [employeeId, setEmployeeId] = useState("");
  const [status, setStatus] = useState<Attendance | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchStatus = (id: string) => {
    setLoading(true);
    fetch(`/api/attendance/today?employee_id=${id}`)
      .then((res) => res.json())
      .then((data) => setStatus(data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (!employeeId) {
      setStatus(null);
      return;
    }
    fetchStatus(employeeId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [employeeId]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Mark Attendance for Employee</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <select
          className="flex h-10 w-full max-w-xs rounded-md border border-border bg-background px-3 text-sm"
          value={employeeId}
          onChange={(e) => setEmployeeId(e.target.value)}
        >
          <option value="">Select an employee</option>
          {employees.filter((e) => !e.is_super_admin).map((e) => (
            <option key={e.id} value={e.id}>
              {e.full_name}
            </option>
          ))}
        </select>

        {employeeId && !loading && (
          <CheckInOutButton
            employeeId={employeeId}
            checkedIn={Boolean(status?.check_in_time)}
            checkedOut={Boolean(status?.check_out_time)}
            onDone={() => fetchStatus(employeeId)}
          />
        )}
      </CardContent>
    </Card>
  );
}
