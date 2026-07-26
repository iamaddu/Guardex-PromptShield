import type { UserRole } from "@/features/auth/types";
export type { UserRole };

/** A managed account, as returned by the API. Mirrors the backend's UserRead schema. */
export interface ManagedUser {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserListResponse {
  items: ManagedUser[];
  count: number;
}

/** Payload for creating a user. Mirrors the backend's UserCreate schema. */
export interface UserCreateInput {
  email: string;
  password: string;
  role: UserRole;
}

/** Payload for updating a user. Mirrors the backend's UserUpdate schema -- both fields optional. */
export interface UserUpdateInput {
  role?: UserRole;
  is_active?: boolean;
}
