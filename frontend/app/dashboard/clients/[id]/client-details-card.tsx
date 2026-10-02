"use client";

import { useState } from "react";
import { Pencil } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Client } from "@/types";

import { EditClientForm } from "./edit-client-form";

export function ClientDetailsCard({ client, canEdit }: { client: Client; canEdit: boolean }) {
  const [editing, setEditing] = useState(false);

  if (editing) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Edit Client</CardTitle>
        </CardHeader>
        <CardContent>
          <EditClientForm client={client} onDone={() => setEditing(false)} />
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
          <p className="text-muted-foreground">Email</p>
          <p>{client.email ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Phone</p>
          <p>{client.phone ?? "—"}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Country</p>
          <p>{client.country ?? "—"}</p>
        </div>
        {client.website && (
          <div>
            <p className="text-muted-foreground">Website</p>
            <p>{client.website}</p>
          </div>
        )}
        {client.address && (
          <div>
            <p className="text-muted-foreground">Address</p>
            <p>{client.address}</p>
          </div>
        )}
        {client.description && (
          <div className="sm:col-span-3">
            <p className="text-muted-foreground">Description</p>
            <p>{client.description}</p>
          </div>
        )}
        {client.notes && (
          <div className="sm:col-span-3">
            <p className="text-muted-foreground">Notes</p>
            <p>{client.notes}</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
