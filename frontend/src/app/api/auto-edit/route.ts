import { NextResponse } from "next/server";

import { createProxyResponse, fetchBackend } from "@/server/backend-api";
import { getServerSession } from "@/server/session";

/**
 * Same-origin proxy for `GET /auto-edit` (backend `api/routes/auto_edit.py`): whether the deployment runs the
 * Auto Edit beta and which local tracks it can offer. An older backend answers 404, which the panel reads as
 * "not offered".
 */
export async function GET(request: Request) {
  const session = await getServerSession();
  if (!session?.user?.id) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  let upstream: Response;
  try {
    upstream = await fetchBackend("/auto-edit", {
      method: "GET",
      signal: request.signal,
      userId: session.user.id,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ error: "Auto Edit is unavailable" }, { status: 502 });
  }
  return createProxyResponse(upstream);
}
