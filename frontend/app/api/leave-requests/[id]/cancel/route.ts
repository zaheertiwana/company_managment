import { NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function PUT(_request: Request, { params }: { params: { id: string } }) {
  try {
    const result = await serverApiFetch(`/api/leave-requests/${params.id}/cancel`, { method: "PUT" });
    return NextResponse.json(result);
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
