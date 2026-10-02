"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Department, Employee } from "@/types";

import { EditEmployeeForm } from "./edit-employee-form";

export function EmployeeProfileCard({
  employee,
  manager,
  departments,
  managers,
  canEdit,
}: {
  employee: Employee;
  manager: Employee | undefined;
  departments: Department[];
  managers: Employee[];
  canEdit: boolean;
}) {
  const [editing, setEditing] = useState(false);

  if (editing) {
    return (
      <EditEmployeeForm
        employee={employee}
        departments={departments}
        managers={managers}
        onDone={() => setEditing(false)}
      />
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Profile</CardTitle>
          {canEdit && (
            <Button variant="ghost" size="sm" onClick={() => setEditing(true)}>
              <Pencil className="h-3.5 w-3.5" />
              Edit
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-3">
        <div>
          <p className="text-muted-foreground">Phone</p>
          <p>{employee.phone ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Manager</p>
          <p>{manager?.full_name ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Joined</p>
          <p>{employee.joining_date ? new Date(employee.joining_date).toLocaleDateString() : "—"}</p>
        </div>
        {employee.bio && (
          <div className="sm:col-span-3">
            <p className="text-muted-foreground">Bio</p>
            <p>{employee.bio}</p>
          </div>
        )}
        {employee.skills && employee.skills.length > 0 && (
          <div className="sm:col-span-3">
            <p className="mb-1 text-muted-foreground">Skills</p>
            <div className="flex flex-wrap gap-1.5">
              {employee.skills.map((s) => (
                <Badge key={s} variant="outline">
                  {s}
                </Badge>
              ))}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
