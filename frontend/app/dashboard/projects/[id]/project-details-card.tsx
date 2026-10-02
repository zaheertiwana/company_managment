"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Client, Employee, Project } from "@/types";

import { EditProjectForm } from "./edit-project-form";

export function ProjectDetailsCard({
  project,
  client,
  manager,
  clients,
  managers,
  canEdit,
}: {
  project: Project;
  client: Client | undefined;
  manager: Employee | undefined;
  clients: Client[];
  managers: Employee[];
  canEdit: boolean;
}) {
  const [editing, setEditing] = useState(false);

  if (editing) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Edit Project</CardTitle>
        </CardHeader>
        <CardContent>
          <EditProjectForm
            project={project}
            clients={clients}
            managers={managers}
            onDone={() => setEditing(false)}
          />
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
      <CardContent className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-3">
        <div>
          <p className="text-muted-foreground">Client</p>
          <p>{client?.name ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Manager</p>
          <p>{manager?.full_name ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Budget</p>
          <p>{project.budget != null ? project.budget.toLocaleString() : "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Start Date</p>
          <p>{project.start_date ? new Date(project.start_date).toLocaleDateString() : "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Expected End</p>
          <p>{project.expected_end_date ? new Date(project.expected_end_date).toLocaleDateString() : "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Actual End</p>
          <p>{project.actual_end_date ? new Date(project.actual_end_date).toLocaleDateString() : "—"}</p>
        </div>
        {project.technologies && project.technologies.length > 0 && (
          <div className="sm:col-span-3">
            <p className="text-muted-foreground">Technologies</p>
            <p>{project.technologies.join(", ")}</p>
          </div>
        )}
        {project.requirements && (
          <div className="sm:col-span-3">
            <p className="text-muted-foreground">Requirements</p>
            <p>{project.requirements}</p>
          </div>
        )}
        {project.notes && (
          <div className="sm:col-span-3">
            <p className="text-muted-foreground">Notes</p>
            <p>{project.notes}</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
