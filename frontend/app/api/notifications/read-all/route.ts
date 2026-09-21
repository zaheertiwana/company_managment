import { NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function PUT() {
  try {
    await serverApiFetch("/api/notifications/read-all", { method: "PUT" });
    return NextResponse.json({ success: true });
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
