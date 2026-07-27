export type UserRole = "Admin" | "Analyst" | "Viewer";

/** The logged-in user, as returned by POST /auth/login and GET /auth/me. Mirrors the backend's UserRead schema. */
export interface AuthUser {
  id: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
