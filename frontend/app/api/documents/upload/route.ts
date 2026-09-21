import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

import { AUTH_COOKIES, BACKEND_URL } from "@/lib/config";
import { parseBackendError } from "@/lib/server-api";

export async function POST(request: NextRequest) {
  const accessToken = cookies().get(AUTH_COOKIES.access)?.value;
  const formData = await request.formData();

  const backendRes = await fetch(`${BACKEND_URL}/api/documents/upload`, {
    method: "POST",
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : undefined,
    body: formData,
    cache: "no-store",
  });

  if (!backendRes.ok) {
    const text = await backendRes.text();
    return NextResponse.json(parseBackendError(text), { status: backendRes.status });
  }

  return NextResponse.json(await backendRes.json(), { status: 201 });
}
