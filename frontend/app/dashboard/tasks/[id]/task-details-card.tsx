"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Employee, Task } from "@/types";

import { EditTaskForm } from "./edit-task-form";

export function TaskDetailsCard({
  task,
  assignee,
  creator,
  employees,
  canEdit,
}: {
  task: Task;
  assignee: Employee | undefined;
  creator: Employee | undefined;
  employees: Employee[];
  canEdit: boolean;
}) {
  const [editing, setEditing] = useState(false);

  if (editing) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Edit Task</CardTitle>
        </CardHeader>
        <CardContent>
          <EditTaskForm task={task} employees={employees} onDone={() => setEditing(false)} />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Details</CardTitle>
          {canEdit && (
            <Button variant="ghost" size="sm" onClick={() => setEditing(true)}>
              <Pencil className="h-3.5 w-3.5" />
              Edit
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
        <div>
          <p className="text-muted-foreground">Assigned To</p>
          <p>{assignee?.full_name ?? "Unassigned"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Created By</p>
          <p>{creator?.full_name ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Due Date</p>
          <p>{task.due_date ? new Date(task.due_date).toLocaleDateString() : "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Estimated / Actual Hours</p>
          <p>
            {task.estimated_hours ?? "—"} / {task.actual_hours ?? "—"}
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
