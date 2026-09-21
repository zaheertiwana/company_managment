import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, Employee, LeaveRequest, LeaveStatus } from "@/types";

import { CancelButton, ReviewButtons } from "./leave-actions";
import { LeaveRequestForm } from "./leave-request-form";

const STATUS_VARIANT: Record<LeaveStatus, "success" | "secondary" | "warning" | "destructive"> = {
  PENDING: "warning",
  APPROVED: "success",
  REJECTED: "destructive",
  CANCELLED: "secondary",
};

const REVIEWER_ROLES = new Set(["ADMIN", "HR", "MANAGER"]);

export default async function LeaveRequestsPage() {
  const [currentUser, requests, employees] = await Promise.all([
    serverApiFetch<CurrentUser>("/api/auth/me"),
    serverApiFetch<LeaveRequest[]>("/api/leave-requests"),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);
  const employeeById = new Map(employees.map((e) => [e.id, e]));
  const canReview = REVIEWER_ROLES.has(currentUser.role);

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Leave Requests</h1>

      <LeaveRequestForm />

      <Card>
        <CardHeader>
          <CardTitle>{canReview ? "All Requests" : "My Requests"}</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                {canReview && <th className="px-6 py-3 font-medium">Employee</th>}
                <th className="px-6 py-3 font-medium">Type</th>
                <th className="px-6 py-3 font-medium">Dates</th>
                <th className="px-6 py-3 font-medium">Reason</th>
                <th className="px-6 py-3 font-medium">Status</th>
                <th className="px-6 py-3 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {requests.map((req) => (
                <tr key={req.id}>
                  {canReview && (
                    <td className="px-6 py-3 font-medium">
                      {employeeById.get(req.employee_id)?.full_name ?? req.employee_id}
                    </td>
                  )}
                  <td className="px-6 py-3 text-muted-foreground">{req.leave_type}</td>
                  <td className="px-6 py-3 text-muted-foreground">
                    {new Date(req.start_date).toLocaleDateString()} – {new Date(req.end_date).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">{req.reason ?? "—"}</td>
                  <td className="px-6 py-3">
                    <Badge variant={STATUS_VARIANT[req.status]}>{req.status}</Badge>
                  </td>
                  <td className="px-6 py-3">
                    {req.status === "PENDING" && canReview && <ReviewButtons leaveId={req.id} />}
                    {req.status === "PENDING" && req.employee_id === currentUser.employee_id && (
                      <CancelButton leaveId={req.id} />
                    )}
                  </td>
                </tr>
              ))}
              {requests.length === 0 && (
                <tr>
                  <td colSpan={canReview ? 6 : 5} className="px-6 py-8 text-center text-muted-foreground">
                    No leave requests yet.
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
