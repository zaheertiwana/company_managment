import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { serverApiFetch } from "@/lib/server-api";
import type { CurrentUser, Department, Employee } from "@/types";

import { CreateEmployeeForm } from "./create-employee-form";

const STATUS_VARIANT: Record<Employee["employment_status"], "success" | "secondary" | "warning" | "destructive"> = {
  ACTIVE: "success",
  ON_LEAVE: "warning",
  INACTIVE: "secondary",
  TERMINATED: "destructive",
};

const CAN_CREATE_ROLES = new Set(["ADMIN", "HR"]);

export default async function EmployeesPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");
  const canCreate = CAN_CREATE_ROLES.has(currentUser.role);

  const [employees, departments] = await Promise.all([
    serverApiFetch<Employee[]>("/api/employees"),
    canCreate
      ? serverApiFetch<Department[]>("/api/departments").catch(() => [] as Department[])
      : Promise.resolve([] as Department[]),
  ]);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">Employees</h1>
        <span className="text-sm text-muted-foreground">{employees.length} total</span>
      </div>

      {canCreate && <CreateEmployeeForm departments={departments} managers={employees} />}

      <Card>
        <CardHeader>
          <CardTitle>Directory</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-6 py-3 font-medium">Name</th>
                <th className="px-6 py-3 font-medium">Code</th>
                <th className="px-6 py-3 font-medium">Designation</th>
                <th className="px-6 py-3 font-medium">Joined</th>
                <th className="px-6 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {employees.map((emp) => (
                <tr key={emp.id} className="cursor-pointer hover:bg-accent/50">
                  <td className="px-6 py-3 font-medium">
                    <Link href={`/dashboard/employees/${emp.id}`} className="block">
                      {emp.full_name}
                    </Link>
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">
                    <Link href={`/dashboard/employees/${emp.id}`} className="block">
                      {emp.employee_code}
                    </Link>
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">
                    <Link href={`/dashboard/employees/${emp.id}`} className="block">
                      {emp.designation ?? "—"}
                    </Link>
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">
                    <Link href={`/dashboard/employees/${emp.id}`} className="block">
                      {emp.joining_date ? new Date(emp.joining_date).toLocaleDateString() : "—"}
                    </Link>
                  </td>
                  <td className="px-6 py-3">
                    <Badge variant={STATUS_VARIANT[emp.employment_status]}>{emp.employment_status}</Badge>
                  </td>
                </tr>
              ))}
              {employees.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-muted-foreground">
                    No employees yet.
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
