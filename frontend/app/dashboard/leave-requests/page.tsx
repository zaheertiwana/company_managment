import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, Employee, LeaveRequest } from "@/types";

import { LeaveRequestForm } from "./leave-request-form";
import { LeaveRequestRow } from "./leave-request-row";

const REVIEWER_ROLES = new Set(["ADMIN", "HR", "MANAGER"]);

export default async function LeaveRequestsPage() {
  const [currentUser, requests, employees] = await Promise.all([
    serverApiFetch<CurrentUser>("/api/auth/me"),
    serverApiFetch<LeaveRequest[]>("/api/leave-requests"),
    serverApiFetch<Employee[]>("/api/employees").catch(() => [] as Employee[]),
  ]);
  const employeeById = new Map(employees.map((e) => [e.id, e]));
  const canReview = REVIEWER_ROLES.has(currentUser.role);
  const canSubmit = currentUser.role !== "ADMIN";

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Leave Requests</h1>

      {canSubmit && <LeaveRequestForm />}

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
                <LeaveRequestRow
                  key={req.id}
                  request={req}
                  employeeName={employeeById.get(req.employee_id)?.full_name ?? req.employee_id}
                  canReview={canReview}
                  isOwn={req.employee_id === currentUser.employee_id}
                />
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
