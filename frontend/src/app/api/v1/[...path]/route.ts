// Forwards /api/v1/* to the FastAPI backend. Reading API_URL at request time (not at build
// time, as NEXT_PUBLIC_* would) lets one Docker image run against any backend.

const API_URL = () => process.env.API_URL ?? "http://localhost:8000";

export async function GET(request: Request, ctx: RouteContext<"/api/v1/[...path]">) {
  const { path } = await ctx.params;
  const { search } = new URL(request.url);
  const target = `${API_URL()}/api/v1/${path.map(encodeURIComponent).join("/")}${search}`;
  try {
    const upstream = await fetch(target, { cache: "no-store" });
    return new Response(upstream.body, {
      status: upstream.status,
      headers: { "content-type": upstream.headers.get("content-type") ?? "application/json" },
    });
  } catch {
    return Response.json({ detail: "Aurora API is unreachable" }, { status: 502 });
  }
}
