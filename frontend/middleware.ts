import { NextRequest, NextResponse } from "next/server";

import { AUTH_COOKIES, BACKEND_URL } from "@/lib/config";

function isExpiredOrUnreadable(token: string): boolean {
  try {
    const payload = token.split(".")[1];
    const base64 = payload.replace(/-/g, "+").replace(/_/g, "/").padEnd(payload.length + ((4 - (payload.length % 4)) % 4), "=");
    const { exp } = JSON.parse(atob(base64)) as { exp?: number };
    if (!exp) return true;
    // Refresh a little early so the page's own requests don't race the expiry.
    return Date.now() >= exp * 1000 - 5000;
  } catch {
    return true;
  }
}

export async function middleware(request: NextRequest) {
  const accessToken = request.cookies.get(AUTH_COOKIES.access)?.value;
  const refreshToken = request.cookies.get(AUTH_COOKIES.refresh)?.value;

  if (!accessToken && !refreshToken) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", request.nextUrl.pathname);
    return NextResponse.redirect(loginUrl);
  }

  if (!accessToken || isExpiredOrUnreadable(accessToken)) {
    if (!refreshToken) {
      const loginUrl = new URL("/login", request.url);
      loginUrl.searchParams.set("next", request.nextUrl.pathname);
      return NextResponse.redirect(loginUrl);
    }

    try {
      const refreshRes = await fetch(`${BACKEND_URL}/api/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
        cache: "no-store",
      });

      if (!refreshRes.ok) throw new Error("refresh failed");
      const { access_token, refresh_token } = await refreshRes.json();

      // Rewrite the Cookie header on the forwarded request directly. NextRequest's
      // `cookies.set()` does not reliably rewrite the underlying header that
      // next/headers' cookies() reads downstream — without this, the current
      // request's Server Components still see the stale/expired token and 401.
      const forwardedHeaders = new Headers(request.headers);
      const remainingCookies = (forwardedHeaders.get("cookie") ?? "")
        .split(";")
        .map((pair) => pair.trim())
        .filter(Boolean)
        .filter(
          (pair) => !pair.startsWith(`${AUTH_COOKIES.access}=`) && !pair.startsWith(`${AUTH_COOKIES.refresh}=`)
        );
      remainingCookies.push(`${AUTH_COOKIES.access}=${access_token}`);
      remainingCookies.push(`${AUTH_COOKIES.refresh}=${refresh_token}`);
      forwardedHeaders.set("cookie", remainingCookies.join("; "));

      const response = NextResponse.next({ request: { headers: forwardedHeaders } });
      const isProd = process.env.NODE_ENV === "production";
      response.cookies.set(AUTH_COOKIES.access, access_token, {
        httpOnly: true, secure: isProd, sameSite: "lax", path: "/", maxAge: 60 * 30,
      });
      response.cookies.set(AUTH_COOKIES.refresh, refresh_token, {
        httpOnly: true, secure: isProd, sameSite: "lax", path: "/", maxAge: 60 * 60 * 24 * 7,
      });
      return response;
    } catch {
      const loginUrl = new URL("/login", request.url);
      loginUrl.searchParams.set("next", request.nextUrl.pathname);
      const response = NextResponse.redirect(loginUrl);
      response.cookies.delete(AUTH_COOKIES.access);
      response.cookies.delete(AUTH_COOKIES.refresh);
      return response;
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*"],
};
