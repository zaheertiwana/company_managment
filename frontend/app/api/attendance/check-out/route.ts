import { NextRequest, NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function POST(request: NextRequest) {
  const employeeId = request.nextUrl.searchParams.get("employee_id");
  const path = employeeId
    ? `/api/attendance/check-out?employee_id=${employeeId}`
    : "/api/attendance/check-out";
  try {
    const result = await serverApiFetch(path, { method: "POST" });
    return NextResponse.json(result);
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
