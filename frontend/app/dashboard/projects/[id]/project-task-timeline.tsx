import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Employee, Task, TaskStatus } from "@/types";

const STATUS_VARIANT: Record<TaskStatus, "success" | "secondary" | "warning" | "destructive" | "outline"> = {
  TODO: "outline",
  IN_PROGRESS: "warning",
  REVIEW: "secondary",
  BLOCKED: "destructive",
  COMPLETED: "success",
  CANCELLED: "secondary",
};

function formatRange(start: string | null, due: string | null): string {
  if (!start && !due) return "No dates set";
  if (start && due) return `${new Date(start).toLocaleDateString()} – ${new Date(due).toLocaleDateString()}`;
  if (start) return `Starts ${new Date(start).toLocaleDateString()}`;
  return `Due ${new Date(due as string).toLocaleDateString()}`;
}

export function ProjectTaskTimeline({ tasks, employeeById }: { tasks: Task[]; employeeById: Map<string, Employee> }) {
  // Scheduled tasks first (earliest start/due date first), unscheduled ones at the end.
  const sorted = [...tasks].sort((a, b) => {
    const aDate = a.start_date ?? a.due_date;
    const bDate = b.start_date ?? b.due_date;
    if (!aDate && !bDate) return 0;
    if (!aDate) return 1;
    if (!bDate) return -1;
    return aDate.localeCompare(bDate);
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Timeline</CardTitle>
      </CardHeader>
      <CardContent>
        {sorted.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No tasks yet. Add tasks with start/due dates to build out the project timeline.
          </p>
        ) : (
          <ul className="flex flex-col gap-4 border-l border-border pl-4">
            {sorted.map((task) => {
              const assignees = task.assignee_ids
                .map((id) => employeeById.get(id)?.full_name)
                .filter(Boolean) as string[];
              return (
                <li key={task.id}>
                  <Link href={`/dashboard/tasks/${task.id}`} className="text-sm font-medium hover:underline">
                    {task.title}
                  </Link>
                  <div className="mt-0.5 flex flex-wrap items-center gap-2">
                    <span className="text-xs text-muted-foreground">
                      {formatRange(task.start_date, task.due_date)}
                    </span>
                    <Badge variant={STATUS_VARIANT[task.status]}>{task.status.replace("_", " ")}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {assignees.length > 0 ? assignees.join(", ") : "Unassigned"}
                  </p>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
