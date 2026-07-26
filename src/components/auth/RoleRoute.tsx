import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "@/features/auth/context/AuthContext";
import type { UserRole } from "@/features/auth/types";

interface RoleRouteProps {
  roles: UserRole[];
}

/**
 * Route-level counterpart to `RequireRole` -- sits inside
 * `ProtectedRoute` (so `user` is already guaranteed non-null) and
 * redirects to the dashboard if the logged-in user's role isn't
 * allowed, instead of hiding a button. Use for whole pages that are
 * role-restricted (e.g. `/users`, Admin only), not individual actions
 * within a shared page.
 */
export function RoleRoute({ roles }: RoleRouteProps) {
  const { hasRole } = useAuth();
  return hasRole(...roles) ? <Outlet /> : <Navigate to="/" replace />;
}
