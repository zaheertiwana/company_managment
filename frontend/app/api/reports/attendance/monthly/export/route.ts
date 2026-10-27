import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { AUTH_COOKIES, BACKEND_URL } from "@/lib/config";

export async function GET(request: NextRequest) {
  const accessToken = cookies().get(AUTH_COOKIES.access)?.value;
  const qs = request.nextUrl.searchParams.toString();
  const path = `/api/reports/attendance/monthly/export${qs ? `?${qs}` : ""}`;

  const res = await fetch(`${BACKEND_URL}${path}`, {
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    cache: "no-store",
  });

  if (!res.ok) {
    const body = await res.text();
    return new NextResponse(body || res.statusText, { status: res.status });
  }

  const buffer = await res.arrayBuffer();
  return new NextResponse(buffer, {
    status: 200,
    headers: {
      "Content-Type":
        res.headers.get("Content-Type") ??
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      "Content-Disposition":
        res.headers.get("Content-Disposition") ?? 'attachment; filename="attendance.xlsx"',
    },
  });
}
