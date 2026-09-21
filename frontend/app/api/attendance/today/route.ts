import { NextRequest, NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function GET(request: NextRequest) {
  const employeeId = request.nextUrl.searchParams.get("employee_id");
  const path = employeeId ? `/api/attendance/today?employee_id=${employeeId}` : "/api/attendance/today";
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
