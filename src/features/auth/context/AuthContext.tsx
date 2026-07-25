import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import * as authApi from "@/features/auth/api/authApi";
import { setAuthToken, clearAuthToken, getAuthToken, setUnauthorizedHandler } from "@/lib/api/client";
import type { AuthUser } from "@/features/auth/types";

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Wire the client's 401 callback once, so any expired/invalid token
  // anywhere in the app clears auth state and drops back to /login
  // (via ProtectedRoute) instead of showing a raw 401 error.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearAuthToken();
      setUser(null);
    });
  }, []);

  useEffect(() => {
    const token = getAuthToken();
    if (!token) {
      setIsLoading(false);
      return;
    }
    authApi
      .fetchMe()
      .then(setUser)
      .catch(() => {
        clearAuthToken();
        setUser(null);
      })
      .finally(() => setIsLoading(false));
  }, []);

  async function login(email: string, password: string) {
    const res = await authApi.login(email, password);
    setAuthToken(res.access_token);
    setUser(res.user);
  }

  async function register(email: string, fullName: string, password: string) {
    const res = await authApi.register(email, fullName, password);
    setAuthToken(res.access_token);
    setUser(res.user);
  }

  function logout() {
    clearAuthToken();
    setUser(null);
  }

  const value = useMemo(() => ({ user, isLoading, login, register, logout }), [user, isLoading]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider.");
  return ctx;
}