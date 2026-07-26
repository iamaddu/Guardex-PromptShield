/** Mirrors the backend's UserRead schema (app/schemas/auth.py). */
export type UserRole = "Admin" | "Analyst" | "Viewer";

export interface AuthUser {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
