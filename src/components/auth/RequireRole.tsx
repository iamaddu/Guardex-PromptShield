import type { ReactNode } from "react";
import { useAuth } from "@/features/auth/context/AuthContext";
import type { UserRole } from "@/features/auth/types";

interface RequireRoleProps {
  roles: UserRole[];
  children: ReactNode;
  /** Rendered instead when the current user's role isn't in `roles`. Defaults to nothing. */
  fallback?: ReactNode;
}

/**
 * Renders `children` only if the logged-in user's role is one of
 * `roles` -- for hiding buttons/actions the backend would reject with
 * a 403 anyway (see the role matrix in app/api/routes/*.py). This is
 * a UX convenience, not a security boundary: the backend's
 * `require_role` is what actually enforces access.
 */
export function RequireRole({ roles, children, fallback = null }: RequireRoleProps) {
  const { hasRole } = useAuth();
  return hasRole(...roles) ? <>{children}</> : <>{fallback}</>;
}
