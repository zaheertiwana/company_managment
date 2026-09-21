export const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

export const AUTH_COOKIES = {
  access: "access_token",
  refresh: "refresh_token",
} as const;
