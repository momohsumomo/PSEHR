export default {
  async fetch(request, env) {
    if (!env.ORIGIN) {
      return new Response("來源尚未接上", { status: 503, headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    const incoming = new URL(request.url);
    const origin = new URL(env.ORIGIN);
    origin.pathname = incoming.pathname;
    origin.search = incoming.search;
    const headers = new Headers(request.headers);
    headers.delete("host");
    headers.set("X-Forwarded-Host", incoming.host);
    headers.set("X-Forwarded-Proto", incoming.protocol.replace(":", ""));
    const assertion = headers.get("Cf-Access-Jwt-Assertion");
    if (assertion) headers.set("X-Mediedu-Access-Jwt", assertion);
    const init = { method: request.method, headers, redirect: "manual" };
    if (request.method !== "GET" && request.method !== "HEAD") {
      init.body = await request.arrayBuffer();
    }
    const response = await fetch(new Request(origin, init));
    const location = response.headers.get("location") || "";
    if (!location.startsWith(env.ORIGIN)) return response;
    const outgoing = new Headers(response.headers);
    outgoing.set("location", incoming.origin + location.slice(env.ORIGIN.length));
    return new Response(response.body, { status: response.status, statusText: response.statusText, headers: outgoing });
  },
};
