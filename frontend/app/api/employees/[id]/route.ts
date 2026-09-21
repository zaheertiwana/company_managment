import { NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function DELETE(_request: Request, { params }: { params: { id: string } }) {
  try {
    await serverApiFetch(`/api/employees/${params.id}`, { method: "DELETE" });
    return new NextResponse(null, { status: 204 });
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
