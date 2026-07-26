import { apiRequest } from "@/lib/api/client";
import type {
  ManagedUser,
  UserCreateInput,
  UserListResponse,
  UserUpdateInput,
} from "@/features/users/types";

// Admin-only on the backend (see app/api/routes/users.py) -- every
// call here will 403 for a non-Admin caller. The page that uses this
// is gated by role too, but the backend is the real boundary.
const BASE_PATH = "/users";

export function fetchUsers(): Promise<UserListResponse> {
  return apiRequest<UserListResponse>(BASE_PATH);
}

export function createUser(payload: UserCreateInput): Promise<ManagedUser> {
  return apiRequest<ManagedUser>(BASE_PATH, {
    method: "POST",
    body: payload,
  });
}

export function updateUser(id: string, payload: UserUpdateInput): Promise<ManagedUser> {
  return apiRequest<ManagedUser>(`${BASE_PATH}/${id}`, {
    method: "PATCH",
    body: payload,
  });
}

export function deleteUser(id: string): Promise<void> {
  return apiRequest<void>(`${BASE_PATH}/${id}`, {
    method: "DELETE",
  });
}
