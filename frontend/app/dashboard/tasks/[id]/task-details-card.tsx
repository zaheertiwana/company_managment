"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Employee, Milestone, Task } from "@/types";

import { EditTaskForm } from "./edit-task-form";

export function TaskDetailsCard({
  task,
  assignees,
  creator,
  employees,
  milestones,
  canEdit,
}: {
  task: Task;
  assignees: Employee[];
  creator: Employee | undefined;
  employees: Employee[];
  milestones: Milestone[];
  canEdit: boolean;
}) {
  const [editing, setEditing] = useState(false);
  const milestone = task.milestone_id ? milestones.find((m) => m.id === task.milestone_id) : undefined;

  if (editing) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Edit Task</CardTitle>
        </CardHeader>
        <CardContent>
          <EditTaskForm task={task} employees={employees} milestones={milestones} onDone={() => setEditing(false)} />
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
        <div className="sm:col-span-2">
          <p className="mb-1 text-muted-foreground">Assignees</p>
          {assignees.length === 0 ? (
            <p>Unassigned</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {assignees.map((a) => (
                <Badge key={a.id} variant="secondary">
                  {a.full_name}
                </Badge>
              ))}
            </div>
          )}
        </div>
        <div>
          <p className="text-muted-foreground">Created By</p>
          <p>{creator?.full_name ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Milestone</p>
          <p>{milestone ? `Step ${milestone.sequence}: ${milestone.title}` : "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Due Date</p>
          <p>{task.due_date ? new Date(task.due_date).toLocaleDateString() : "—"}</p>
        </div>
        <div className="sm:col-span-2">
          <p className="text-muted-foreground">Estimated / Actual Hours</p>
          <p>
            {task.estimated_hours ?? "—"} / {task.actual_hours ?? "—"}
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
