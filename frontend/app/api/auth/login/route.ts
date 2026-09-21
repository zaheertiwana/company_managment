import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { AUTH_COOKIES, BACKEND_URL } from "@/lib/config";

export async function POST(request: NextRequest) {
  const body = await request.json();

  const backendRes = await fetch(`${BACKEND_URL}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  if (!backendRes.ok) {
    const detail = await backendRes.json().catch(() => ({ detail: "Login failed" }));
    return NextResponse.json(detail, { status: backendRes.status });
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
