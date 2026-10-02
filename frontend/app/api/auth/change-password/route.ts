import { NextRequest, NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function PUT(request: NextRequest) {
  const body = await request.json();
  try {
    await serverApiFetch("/api/auth/change-password", {
      method: "PUT",
      body: JSON.stringify(body),
    });
    return new NextResponse(null, { status: 204 });
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
