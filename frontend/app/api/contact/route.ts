import { NextRequest, NextResponse } from "next/server";

import { BACKEND_URL } from "@/lib/config";
import { parseBackendError } from "@/lib/server-api";

export async function POST(request: NextRequest) {
  const body = await request.json();

  const backendRes = await fetch(`${BACKEND_URL}/api/public/contact`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  if (!backendRes.ok) {
    const text = await backendRes.text();
    return NextResponse.json(parseBackendError(text), { status: backendRes.status });
  }

  return NextResponse.json(await backendRes.json(), { status: 201 });
}
