import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { AUTH_COOKIES, BACKEND_URL } from "@/lib/config";

export async function POST() {
  const refreshToken = cookies().get(AUTH_COOKIES.refresh)?.value;
  if (!refreshToken) {
    return NextResponse.json({ detail: "No refresh token" }, { status: 401 });
  }

  const backendRes = await fetch(`${BACKEND_URL}/api/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
    cache: "no-store",
  });

  if (!backendRes.ok) {
    cookies().delete(AUTH_COOKIES.access);
    cookies().delete(AUTH_COOKIES.refresh);
    return NextResponse.json({ detail: "Session expired" }, { status: 401 });
  }

  const { access_token, refresh_token } = await backendRes.json();
  const isProd = process.env.NODE_ENV === "production";

  cookies().set(AUTH_COOKIES.access, access_token, {
    httpOnly: true,
    secure: isProd,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 30,
  });
  cookies().set(AUTH_COOKIES.refresh, refresh_token, {
    httpOnly: true,
    secure: isProd,
    sameSite: "lax",
    path: "/",
    maxAge: 60 * 60 * 24 * 7,
  });

  return NextResponse.json({ success: true });
}
