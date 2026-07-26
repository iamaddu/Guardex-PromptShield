import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import * as authApi from "@/features/auth/api/authApi";
import { setUnauthorizedHandler } from "@/lib/api/client";
import type { AuthUser, UserRole } from "@/features/auth/types";

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  /** Re-fetches the current user from the backend. Call after a change that could affect your own account (e.g. changing your own role from the Users page). */
  refresh: () => Promise<void>;
  /** True if the current user's role is one of `roles`. False (never true) while logged out. */
  hasRole: (...roles: UserRole[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Wire the client's session-expired callback once, so an expired
  // refresh token anywhere in the app clears auth state and drops
  // back to /login (via ProtectedRoute) instead of showing a raw 401.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null);
    });
  }, []);

  // The session lives in an httpOnly cookie the frontend can't read,
  // so on boot the only way to know if we're already logged in (e.g.
  // after a page reload) is to ask the backend.
  useEffect(() => {
    authApi
      .fetchMe()
      .then(setUser)
      .catch(() => setUser(null))
      .finally(() => setIsLoading(false));
  }, []);

  async function login(email: string, password: string) {
    const loggedInUser = await authApi.login(email, password);
    setUser(loggedInUser);
  }

  async function logout() {
    try {
      await authApi.logout();
    } finally {
      // Clear local state even if the network call fails -- there's
      // no reason to keep showing the app as "logged in" locally just
      // because the logout request itself couldn't reach the server.
      setUser(null);
    }
  }

  async function refresh() {
    try {
      setUser(await authApi.fetchMe());
    } catch {
      setUser(null);
    }
  }

  function hasRole(...roles: UserRole[]): boolean {
    return user !== null && roles.includes(user.role);
  }

  const value = useMemo(
    () => ({ user, isLoading, login, logout, refresh, hasRole }),
    [user, isLoading]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider.");
  return ctx;
}
