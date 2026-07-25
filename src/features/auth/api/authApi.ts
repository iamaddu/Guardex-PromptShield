import { apiRequest } from "@/lib/api/client";
import type { AuthResponse, AuthUser } from "@/features/auth/types";

export function login(email: string, password: string): Promise<AuthResponse> {
  return apiRequest<AuthResponse>("/auth/login", {
    method: "POST",
    body: { email, password },
    skipAuth: true,
  });
}

export function register(
  email: string,
  full_name: string,
  password: string
): Promise<AuthResponse> {
  return apiRequest<AuthResponse>("/auth/register", {
    method: "POST",
    body: { email, full_name, password },
    skipAuth: true,
  });
}

export function fetchMe(): Promise<AuthUser> {
  return apiRequest<AuthUser>("/auth/me");
}