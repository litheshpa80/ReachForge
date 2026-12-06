import { timingSafeEqual } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";

function safeEqual(left: string, right: string): boolean {
  const a = Buffer.from(left, "utf8");
  const b = Buffer.from(right, "utf8");
  return a.length === b.length && timingSafeEqual(a, b);
}

function challenge(): NextResponse {
  return new NextResponse("ReachForge demo access is protected. Sign in with the demo credentials.", {
    status: 401,
    headers: { "WWW-Authenticate": 'Basic realm="ReachForge Demo", charset="UTF-8"' },
  });
}

export function proxy(request: NextRequest) {
  const username = process.env.DEMO_USERNAME;
  const password = process.env.DEMO_PASSWORD;

  // Local development and local production previews remain usable without
  // deployment secrets. Vercel production fails closed if credentials are missing.
  if (process.env.VERCEL !== "1" && (!username || !password)) {
    return NextResponse.next();
  }

  if (!username || !password) {
    return new NextResponse("Demo access is not configured. Set DEMO_USERNAME and DEMO_PASSWORD.", {
      status: 503,
    });
  }

  const authorization = request.headers.get("authorization") || "";
  if (!authorization.startsWith("Basic ")) return challenge();

  try {
    const decoded = Buffer.from(authorization.slice(6), "base64").toString("utf8");
    const separator = decoded.indexOf(":");
    if (separator < 0) return challenge();

    const suppliedUser = decoded.slice(0, separator);
    const suppliedPassword = decoded.slice(separator + 1);
    if (safeEqual(suppliedUser, username) && safeEqual(suppliedPassword, password)) {
      return NextResponse.next();
    }
  } catch {
    // Malformed credentials are treated as an authentication failure.
  }

  return challenge();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico|robots.txt).*)"],
};
