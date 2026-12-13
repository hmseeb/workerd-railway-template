// Starter Worker for workerd on Railway. Replace it with your own code.
//
//   GET /            HTML page with a visit counter
//   GET /api/count   current count as JSON (does not increment)
//   POST /api/count  increment and return the new count
//   GET /health      200 "ok" for Railway's healthcheck
//
// The count lives in a SQLite-backed Durable Object. workerd runs with
// --data-dir=/data, and /data is a Railway volume, so it survives redeploys.
import { DurableObject } from 'cloudflare:workers';

export class Counter extends DurableObject {
  read() {
    return this.ctx.storage.kv.get('count') ?? 0;
  }

  increment() {
    const count = this.read() + 1;
    this.ctx.storage.kv.put('count', count);
    return count;
  }
}

const page = (name, count) => `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${name}</title>
<style>
  body { font: 16px/1.5 system-ui, sans-serif; max-width: 40rem; margin: 4rem auto; padding: 0 1rem; color: #1f2328; }
  .count { font-size: 3rem; font-weight: 700; margin: 0; }
  code { background: #f3f4f6; padding: 0.1rem 0.3rem; border-radius: 4px; }
</style>
</head>
<body>
<h1>${name}</h1>
<p>This page is served by <a href="https://github.com/cloudflare/workerd">workerd</a>, the open source runtime behind Cloudflare Workers.</p>
<p class="count">${count}</p>
<p>visits, stored in a Durable Object on this service's volume. Redeploy and the number keeps going.</p>
<p>Replace <code>src/index.js</code> and <code>wrangler.jsonc</code> in your repo and push to deploy your own Worker.</p>
</body>
</html>`;

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    const counter = env.COUNTER.get(env.COUNTER.idFromName('visits'));

    if (pathname === '/health') {
      return new Response('ok\n');
    }
    if (pathname === '/api/count') {
      const count = request.method === 'POST' ? await counter.increment() : await counter.read();
      return Response.json({ count });
    }
    if (pathname === '/') {
      const count = await counter.increment();
      return new Response(page(env.APP_NAME, count), {
        headers: { 'content-type': 'text/html; charset=utf-8' },
      });
    }
    return new Response('Not found\n', { status: 404 });
  },
};
