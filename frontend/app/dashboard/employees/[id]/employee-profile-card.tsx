"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Department, Employee } from "@/types";

import { EditEmployeeForm } from "./edit-employee-form";

export function EmployeeProfileCard({
  employee,
  departments,
  canEdit,
}: {
  employee: Employee;
  departments: Department[];
  canEdit: boolean;
}) {
  const [editing, setEditing] = useState(false);

  if (editing) {
    return (
      <EditEmployeeForm
        employee={employee}
        departments={departments}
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
      <CardContent className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2">
        <div>
          <p className="text-muted-foreground">Phone</p>
          <p>{employee.phone ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Joined</p>
          <p>{employee.joining_date ? new Date(employee.joining_date).toLocaleDateString() : "—"}</p>
        </div>
      </CardContent>
    </Card>
  );
}
