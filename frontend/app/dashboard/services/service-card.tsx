"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Service } from "@/types";

import { EditServiceForm } from "./edit-service-form";

export function ServiceCard({ service, canEdit }: { service: Service; canEdit: boolean }) {
  const [editing, setEditing] = useState(false);

  if (editing) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Edit {service.name}</CardTitle>
        </CardHeader>
        <CardContent>
          <EditServiceForm service={service} onDone={() => setEditing(false)} />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between">
          <CardTitle className="text-base">{service.name}</CardTitle>
          <div className="flex items-center gap-2">
            <Badge variant="secondary">{service.category}</Badge>
            {canEdit && (
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => setEditing(true)}>
                <Pencil className="h-3.5 w-3.5" />
              </Button>
            )}
          </div>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm text-muted-foreground">
        {service.description && <p>{service.description}</p>}
        <div className="flex items-center gap-2">
          <Badge variant={service.is_public ? "success" : "outline"}>
            {service.is_public ? "Public" : "Internal"}
          </Badge>
          <Badge variant={service.status === "ACTIVE" ? "success" : "secondary"}>{service.status}</Badge>
        </div>
      </CardContent>
    </Card>
  );
}
