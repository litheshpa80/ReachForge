import { createClient } from "@/lib/supabase/server";

const BACKEND_URL = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

async function forward(request: Request): Promise<Response> {
  const token = process.env.BACKEND_ACCESS_TOKEN || "";
  if (process.env.NODE_ENV === "production" && !token) {
    return Response.json({ detail: "The server-side API access token is not configured." }, { status: 503 });
  }
  const supabase = await createClient();
  const { data: claimsData, error: claimsError } = await supabase.auth.getClaims();
  const claims = claimsData?.claims;
  const { data: { session }, error: sessionError } = await supabase.auth.getSession();
  if (claimsError || sessionError || !claims?.sub || !session?.access_token) {
    return Response.json({ detail: "Your session is missing or expired. Please sign in again." }, { status: 401 });
  }
  const incomingUrl = new URL(request.url);
  const targetUrl = BACKEND_URL + incomingUrl.pathname + incomingUrl.search;
  const headers = new Headers();
  for (const name of ["accept", "content-type"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  if (token) headers.set("x-reachforge-token", token);
  headers.set("Authorization", "Bearer " + session.access_token);
  const hasBody = !["GET", "HEAD"].includes(request.method);
  const body = hasBody ? await request.arrayBuffer() : undefined;
  try {
    const upstream = await fetch(targetUrl, { method: request.method, headers, body, cache: "no-store", redirect: "manual" });
    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    const contentType = upstream.headers.get("content-type");
    if (contentType) responseHeaders.set("content-type", contentType);
    const disposition = upstream.headers.get("content-disposition");
    if (disposition) responseHeaders.set("content-disposition", disposition);
    return new Response(upstream.status === 204 ? null : upstream.body, { status: upstream.status, headers: responseHeaders });
  } catch {
    return Response.json({ detail: "ReachForge API is temporarily unavailable." }, { status: 502 });
  }
}
export const GET = forward;
export const HEAD = forward;
export const POST = forward;
export const PUT = forward;
export const PATCH = forward;
export const DELETE = forward;
export const OPTIONS = forward;
