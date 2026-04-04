import { NextRequest, NextResponse } from "next/server";

const ALLOWED_HOSTS = new Set(["image.pollinations.ai"]);

export async function GET(request: NextRequest) {
  const raw = request.nextUrl.searchParams.get("url");
  if (!raw) {
    return NextResponse.json({ error: "missing url" }, { status: 400 });
  }

  let parsed: URL;
  try {
    parsed = new URL(raw);
  } catch {
    return NextResponse.json({ error: "invalid url" }, { status: 400 });
  }

  if (parsed.protocol !== "https:" || !ALLOWED_HOSTS.has(parsed.hostname)) {
    return NextResponse.json({ error: "forbidden host" }, { status: 403 });
  }

  const upstream = await fetch(parsed.toString(), {
    cache: "no-store",
    headers: { Accept: "image/*" },
  });

  if (!upstream.ok) {
    return NextResponse.json({ error: "upstream failed" }, { status: 502 });
  }

  const buf = await upstream.arrayBuffer();
  const ct = upstream.headers.get("content-type") || "image/png";

  return new NextResponse(buf, {
    headers: {
      "Content-Type": ct.split(";")[0].trim(),
      "Cache-Control": "public, max-age=300",
    },
  });
}
