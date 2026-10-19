import { CheckInOutButton } from "@/components/dashboard/checkin-button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatBusinessTime } from "@/lib/datetime";
import { serverApiFetch } from "@/lib/server-api";
import type { Attendance, CurrentUser, Employee } from "@/types";

import { AttendanceRow } from "./attendance-row";
import { MarkAttendanceForEmployee } from "./mark-attendance";

// HR can view everyone's attendance but, like any other employee, can only check
// itself in/out — only Admin can mark or correct attendance on someone else's behalf.
const CAN_MARK_FOR_OTHERS = new Set(["ADMIN"]);

function formatDuration(minutes: number | null) {
  if (minutes === null) return "—";
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}

export default async function AttendancePage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");
  const canMarkForOthers = CAN_MARK_FOR_OTHERS.has(currentUser.role);

  const [today, records, employees] = await Promise.all([
    serverApiFetch<Attendance | null>("/api/attendance/today"),
    serverApiFetch<Attendance[]>("/api/attendance"),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);
  const employeeById = new Map(employees.map((e) => [e.id, e]));

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold">Attendance</h1>
        <p className="text-sm text-muted-foreground">Shift 10:00 AM – 5:00 PM · 7 hours · Asia/Karachi</p>
      </div>

      {canMarkForOthers && <MarkAttendanceForEmployee employees={employees} />}

      {!currentUser.is_super_admin && (
        <Card>
          <CardHeader>
            <CardTitle>Today</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex gap-6 text-sm">
              <div>
                <p className="text-muted-foreground">Check In</p>
                <p className="text-lg font-semibold">{formatBusinessTime(today?.check_in_time ?? null)}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Check Out</p>
                <p className="text-lg font-semibold">{formatBusinessTime(today?.check_out_time ?? null)}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Total</p>
                <p className="text-lg font-semibold">{formatDuration(today?.total_minutes ?? null)}</p>
              </div>
            </div>
            <CheckInOutButton
              checkedIn={Boolean(today?.check_in_time)}
              checkedOut={Boolean(today?.check_out_time)}
            />
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>History</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-6 py-3 font-medium">Employee</th>
                <th className="px-6 py-3 font-medium">Date</th>
                <th className="px-6 py-3 font-medium">Check In</th>
                <th className="px-6 py-3 font-medium">Check Out</th>
                <th className="px-6 py-3 font-medium">Total</th>
                <th className="px-6 py-3 font-medium">Status</th>
                <th className="px-6 py-3 font-medium" />
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {records.map((rec) => (
                <AttendanceRow
                  key={rec.id}
                  record={rec}
                  employeeName={employeeById.get(rec.employee_id)?.full_name ?? rec.employee_id}
                  canEdit={canMarkForOthers}
                />
              ))}
              {records.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-6 py-8 text-center text-muted-foreground">
                    No attendance records yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}
