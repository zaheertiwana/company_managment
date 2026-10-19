import { ShieldCheck } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { DeleteButton } from "@/components/dashboard/delete-button";
import { serverApiFetch } from "@/lib/server-api";
import type { ContactMessage, CurrentUser, Department, UserAccount } from "@/types";

import { CreateUserForm } from "./create-user-form";
import { DepartmentForm } from "./department-form";
import { DepartmentRow } from "./department-row";
import { EmailEdit } from "./email-edit";
import { ActiveToggle, RoleSelect } from "./role-select";
import { ResetPasswordButton } from "./reset-password-button";
import { UnlockButton } from "./unlock-button";

export default async function SettingsPage() {
  const currentUser = await serverApiFetch<CurrentUser>("/api/auth/me");

  if (currentUser.role !== "ADMIN") {
    return (
      <div className="flex flex-col gap-6">
        <h1 className="text-2xl font-semibold">Settings</h1>
        <Card>
          <CardContent className="p-8 text-center text-muted-foreground">
            Only Admins can access system settings.
          </CardContent>
        </Card>
      </div>
    );
  }

  const [departments, users, messages] = await Promise.all([
    serverApiFetch<Department[]>("/api/departments"),
    serverApiFetch<UserAccount[]>("/api/users"),
    serverApiFetch<ContactMessage[]>("/api/contact-messages"),
  ]);

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Settings</h1>

      <Card>
        <CardHeader>
          <CardTitle>Departments</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <DepartmentForm />
          {departments.length === 0 ? (
            <p className="text-sm text-muted-foreground">No departments yet.</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {departments.map((d) => (
                <DepartmentRow key={d.id} department={d} />
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Users & Roles</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <CreateUserForm />
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-6 py-3 font-medium">Email</th>
                <th className="px-6 py-3 font-medium">Role</th>
                <th className="px-6 py-3 font-medium">Status</th>
                <th className="px-6 py-3 font-medium">Last Login</th>
                <th className="px-6 py-3 font-medium" />
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-6 py-3 font-medium">
                    <div className="flex items-center gap-2">
                      <EmailEdit userId={u.id} email={u.email} />
                      {u.is_super_admin && (
                        <Badge variant="secondary" className="gap-1">
                          <ShieldCheck className="h-3 w-3" />
                          Protected
                        </Badge>
                      )}
                    </div>
                  </td>
                  <td className="px-6 py-3">
                    {u.is_super_admin ? (
                      <span className="text-sm text-muted-foreground">{u.role}</span>
                    ) : (
                      <RoleSelect userId={u.id} currentRole={u.role} />
                    )}
                  </td>
                  <td className="px-6 py-3">
                    <div className="flex flex-col items-start gap-1">
                      {u.is_super_admin ? (
                        <Badge variant="success">Active</Badge>
                      ) : (
                        <ActiveToggle userId={u.id} isActive={u.is_active} />
                      )}
                      {u.is_locked && (
                        <div className="flex items-center gap-1.5">
                          <Badge variant="destructive">Locked</Badge>
                          <UnlockButton userId={u.id} />
                        </div>
                      )}
                    </div>
                  </td>
                  <td className="px-6 py-3 text-muted-foreground">
                    {u.last_login_at ? new Date(u.last_login_at).toLocaleString() : "Never"}
                  </td>
                  <td className="px-6 py-3 text-right">
                    <div className="flex items-center justify-end gap-2">
                      {currentUser.is_super_admin && (
                        <ResetPasswordButton userId={u.id} email={u.email} />
                      )}
                      {!u.is_super_admin && u.id !== currentUser.id && (
                        <DeleteButton
                          url={`/api/users/${u.id}`}
                          confirmMessage={`Delete ${u.email}? They will lose access immediately.`}
                        />
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Contact Messages</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col divide-y divide-border p-0">
          {messages.length === 0 ? (
            <p className="px-6 py-8 text-center text-muted-foreground">No messages yet.</p>
          ) : (
            messages.map((m) => (
              <div key={m.id} className="flex flex-col gap-1 px-6 py-4">
                <div className="flex items-center justify-between">
                  <span className="font-medium">
                    {m.name} <span className="font-normal text-muted-foreground">({m.email})</span>
                  </span>
                  <span className="text-xs text-muted-foreground">
                    {new Date(m.created_at).toLocaleString()}
                  </span>
                </div>
                {m.subject && <p className="text-sm font-medium text-muted-foreground">{m.subject}</p>}
                <p className="text-sm text-muted-foreground">{m.message}</p>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}
