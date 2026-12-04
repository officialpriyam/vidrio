import { NextResponse } from "next/server";

import { createProxyResponse, fetchBackend } from "@/server/backend-api";
import { getServerSession } from "@/server/session";

/**
 * Same-origin proxy for the Auto Edit music library (backend `api/routes/auto_edit.py`): `GET` lists tracks,
 * `POST` (multipart `file`) stores one in the library. The multipart body is forwarded as-is; the general
 * `/api/tasks` proxy reads bodies as text and would corrupt binary uploads.
 */
async function sessionUserId(): Promise<string | null> {
  const session = await getServerSession();
  return session?.user?.id ?? null;
}

export async function GET(request: Request) {
  const userId = await sessionUserId();
  if (!userId) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }
  const upstream = await fetchBackend("/auto-edit/tracks", {
    method: "GET",
    signal: request.signal,
    userId,
    cache: "no-store",
  });
  return createProxyResponse(upstream);
}

export async function POST(request: Request) {
  const userId = await sessionUserId();
  if (!userId) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return NextResponse.json({ error: "Expected a file upload" }, { status: 400 });
  }
  const file = form.get("file");
  if (!(file instanceof File) || file.size === 0) {
    return NextResponse.json({ error: "A music file is required" }, { status: 400 });
  }

  // Forwarding File objects lets undici set the multipart boundary; the backend enforces type and size.
  const body = new FormData();
  body.append("file", file, file.name);

  const upstream = await fetchBackend("/auto-edit/tracks", {
    method: "POST",
    signal: request.signal,
    userId,
    body,
    cache: "no-store",
  });
  return createProxyResponse(upstream);
}
