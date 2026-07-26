import { useCallback, useEffect, useState } from "react";
import { useToast } from "@/components/shared/toast/ToastProvider";
import { ApiError } from "@/lib/api/client";
import * as usersApi from "@/features/users/api/usersApi";
import type { ManagedUser, UserCreateInput, UserUpdateInput } from "@/features/users/types";

function messageFor(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  return fallback;
}

export function useUsers() {
  const [users, setUsers] = useState<ManagedUser[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const { items } = await usersApi.fetchUsers();
      setUsers(items);
    } catch (err) {
      setError(messageFor(err, "Could not load users."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const add = useCallback(
    async (input: UserCreateInput) => {
      try {
        const created = await usersApi.createUser(input);
        setUsers((current) => [...current, created]);
        toast.success(`"${created.email}" was added.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not create the user."));
        return false;
      }
    },
    [toast]
  );

  // Used for both the role <Select> and the active/inactive toggle --
  // both are PATCH /users/{id} with a partial body on the backend.
  const update = useCallback(
    async (id: string, input: UserUpdateInput) => {
      try {
        const updated = await usersApi.updateUser(id, input);
        setUsers((current) => current.map((u) => (u.id === id ? updated : u)));
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not update the user."));
        return false;
      }
    },
    [toast]
  );

  const remove = useCallback(
    async (user: ManagedUser) => {
      try {
        await usersApi.deleteUser(user.id);
        setUsers((current) => current.filter((u) => u.id !== user.id));
        toast.success(`"${user.email}" was deleted.`);
        return true;
      } catch (err) {
        toast.error(messageFor(err, "Could not delete the user."));
        return false;
      }
    },
    [toast]
  );

  return { users, isLoading, error, reload: load, add, update, remove };
}
