import { apiRequest } from "@/lib/api/client";
import type { AuthUser } from "@/features/auth/types";

/**
 * The backend never returns a token in the body -- it sets httpOnly
 * `access_token` / `refresh_token` cookies on the response and just
 * returns the user. There's nothing else for the frontend to store.
 */
export function login(email: string, password: string): Promise<AuthUser> {
  return apiRequest<AuthUser>("/auth/login", {
    method: "POST",
    body: { email, password },
    skipAuthHandling: true,
  });
}

export function logout(): Promise<void> {
  return apiRequest<void>("/auth/logout", {
    method: "POST",
    skipAuthHandling: true,
  });
}

export function fetchMe(): Promise<AuthUser> {
  return apiRequest<AuthUser>("/auth/me");
}

export function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  return apiRequest<void>("/auth/change-password", {
    method: "POST",
    body: { current_password: currentPassword, new_password: newPassword },
  });
}
