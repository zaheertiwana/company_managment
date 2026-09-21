import { NextRequest, NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function PUT(request: NextRequest, { params }: { params: { id: string } }) {
  const body = await request.json();
  try {
    const result = await serverApiFetch(`/api/leave-requests/${params.id}/review`, {
      method: "PUT",
      body: JSON.stringify(body),
    });
    return NextResponse.json(result);
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
