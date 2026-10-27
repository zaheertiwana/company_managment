import { NextRequest, NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function GET(request: NextRequest) {
  const qs = request.nextUrl.searchParams.toString();
  const path = `/api/reports/attendance/monthly${qs ? `?${qs}` : ""}`;
  try {
    const result = await serverApiFetch(path);
    return NextResponse.json(result);
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
