import { NextResponse } from "next/server";

import { ApiError, parseBackendError, serverApiFetch } from "@/lib/server-api";

export async function GET(_request: Request, { params }: { params: { userId: string } }) {
  try {
    const result = await serverApiFetch(`/api/messages/with/${params.userId}`);
    return NextResponse.json(result);
  } catch (err) {
    if (err instanceof ApiError) {
      return NextResponse.json(parseBackendError(err.message), { status: err.status });
    }
    throw err;
  }
}
