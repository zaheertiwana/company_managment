import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { AUTH_COOKIES } from "@/lib/config";

export async function POST() {
  cookies().delete(AUTH_COOKIES.access);
  cookies().delete(AUTH_COOKIES.refresh);
  return NextResponse.json({ success: true });
}
