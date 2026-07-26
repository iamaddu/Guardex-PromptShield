import { useState } from "react";
import { Users as UsersIcon, AlertTriangle, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/shared/PageHeader";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Select } from "@/components/ui/select";
import { useUsers } from "@/features/users/hooks/useUsers";
import { UserFormDialog } from "@/features/users/components/UserFormDialog";
import { DeleteUserDialog } from "@/features/users/components/DeleteUserDialog";
import { useAuth } from "@/features/auth/context/AuthContext";
import type { ManagedUser, UserRole } from "@/features/users/types";

export function UsersPage() {
  const { users, isLoading, error, reload, add, update, remove } = useUsers();
  const { user: currentUser, refresh } = useAuth();

  const [isAddOpen, setIsAddOpen] = useState(false);
  const [deletingUser, setDeletingUser] = useState<ManagedUser | undefined>(undefined);

  async function handleRoleChange(user: ManagedUser, role: UserRole) {
    const success = await update(user.id, { role });
    // The backend re-derives the caller's role from the DB on every
    // request rather than trusting a role claim in the JWT, so a
    // self-demotion takes effect on the very next API call whether or
    // not the UI knows about it -- refresh AuthContext's user so the
    // sidebar/route guards don't show stale Admin-only affordances.
    if (success && user.id === currentUser?.id) {
      await refresh();
    }
  }

  return (
    <>
      <PageHeader
        title="Users"
        description="Manage who can sign in to PromptShield and what they're allowed to do."
        actions={
          <Button size="sm" onClick={() => setIsAddOpen(true)}>
            Add User
          </Button>
        }
      />

      {isLoading ? (
        <div className="space-y-2 rounded-md border border-border p-4">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-10 w-full" />
          ))}
        </div>
      ) : error ? (
        <div className="space-y-4">
          <EmptyState icon={AlertTriangle} title="Couldn't load users" description={error} />
          <div className="flex justify-center">
            <Button variant="secondary" size="sm" onClick={reload}>
              Retry
            </Button>
          </div>
        </div>
      ) : users.length === 0 ? (
        <EmptyState
          icon={UsersIcon}
          title="No users yet"
          description="Add your team so they can sign in and start working."
        />
      ) : (
        <div className="overflow-hidden rounded-md border border-border">
          <table className="w-full text-left text-sm">
            <thead className="bg-surface/60 text-xs uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="px-3 py-2 font-medium">Email</th>
                <th className="px-3 py-2 font-medium">Role</th>
                <th className="px-3 py-2 font-medium">Status</th>
                <th className="px-3 py-2 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {users.map((user) => {
                // Mirrors the self-lockout rules in app/api/routes/users.py:
                // an Admin can't deactivate or delete their own account
                // (they can still demote their own role -- another Admin
                // can re-promote them).
                const isSelf = user.id === currentUser?.id;
                const canDeactivate = !(isSelf && user.is_active);

                return (
                  <tr key={user.id} className="align-middle">
                    <td className="px-3 py-2.5 font-medium text-foreground">
                      <div className="flex items-center gap-2">
                        <span className="truncate">{user.email}</span>
                        {isSelf ? (
                          <Badge variant="outline" className="shrink-0 gap-1">
                            <ShieldCheck className="size-3" />
                            You
                          </Badge>
                        ) : null}
                      </div>
                    </td>
                    <td className="px-3 py-2.5">
                      <Select
                        className="h-8 w-36"
                        value={user.role}
                        onChange={(e) => handleRoleChange(user, e.target.value as UserRole)}
                        aria-label={`Role for ${user.email}`}
                      >
                        <option value="Viewer">Viewer</option>
                        <option value="Analyst">Analyst</option>
                        <option value="Admin">Admin</option>
                      </Select>
                    </td>
                    <td className="px-3 py-2.5">
                      <button
                        type="button"
                        onClick={() => update(user.id, { is_active: !user.is_active })}
                        disabled={!canDeactivate}
                        title={canDeactivate ? undefined : "You can't deactivate your own account."}
                        aria-label={`Toggle active status for ${user.email}`}
                      >
                        <Badge
                          variant={user.is_active ? "low" : "info"}
                          className={canDeactivate ? "cursor-pointer" : "cursor-not-allowed opacity-70"}
                        >
                          {user.is_active ? "Active" : "Inactive"}
                        </Badge>
                      </button>
                    </td>
                    <td className="px-3 py-2.5 text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-destructive hover:text-destructive"
                        onClick={() => setDeletingUser(user)}
                        disabled={isSelf}
                        title={isSelf ? "You can't delete your own account." : undefined}
                      >
                        Delete
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <UserFormDialog open={isAddOpen} onClose={() => setIsAddOpen(false)} onSubmit={add} />

      <DeleteUserDialog
        open={Boolean(deletingUser)}
        onClose={() => setDeletingUser(undefined)}
        user={deletingUser}
        onConfirm={remove}
      />
    </>
  );
}
