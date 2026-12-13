# Deploy and Host workerd on Railway

workerd is the open source JavaScript and WebAssembly runtime behind Cloudflare Workers. This template runs the official `cloudflare/workerd` image with a starter Worker and a SQLite-backed Durable Object, keeping all state on a Railway volume.

## About Hosting workerd

workerd serves a normal Wrangler project (`wrangler.jsonc` plus your Worker code) on your own infrastructure. One click gives you:

- a **workerd** service built from a small public repo: a Dockerfile on top of the official distroless image, plus a starter project
- a **volume at /data** where workerd keeps Durable Object storage, KV, D1, queues, workflows and cron state (`--data-dir=/data`)
- a public HTTPS domain and a `/health` healthcheck

Open the service URL after the deploy finishes. The starter page shows a visit counter stored in a Durable Object. Redeploy the service and the count carries on, which proves state lives on the volume and not in the container.

## Common Use Cases

- Self-host Cloudflare Workers code without a Cloudflare account, or keep a portable fallback for code you already run on Workers
- Run Durable Objects for real-time apps: chat rooms, multiplayer games, collaborative documents, one object per user or tenant
- Host AI agents as Durable Objects, each with its own SQLite memory and schedule
- Serve APIs and edge-style request handlers written against web standards (`fetch`, `Request`, `Response`, streams)

## Dependencies for workerd Hosting

- None beyond the single workerd service and its volume.

### Deployment Dependencies

- workerd source and docs: https://github.com/cloudflare/workerd
- Container image notes: https://github.com/cloudflare/workerd/blob/main/docker/README.md
- Template repo (Dockerfile and starter project): https://github.com/hmseeb/workerd-railway-template

### Implementation Details

**Deploy your own Worker.** In the service settings, use **Eject** to copy the template repo into your GitHub account. Then edit `wrangler.jsonc` and `src/` and push. Railway rebuilds and redeploys on every push.

Rules that come from the image:

- Keep `"no_bundle": true` in `wrangler.jsonc`. The image has no esbuild, so `main` and everything it imports must be plain ES modules (`.js` or `.mjs`). Bundle beforehand if you use npm packages, or copy a `cf build` / Vite plugin output into `.cloudflare/output/` and workerd serves that instead.
- Unknown `wrangler.jsonc` fields are errors. KV, D1, R2, Queues, Workflows, Cron Triggers and static assets are experimental in workerd: add `"--experimental"` to the `CMD` in the Dockerfile, for example `CMD ["--data-dir=/data", "--experimental"]`.
- Workers AI, Vectorize, Hyperdrive, Browser Rendering, Email Workers and Containers are not available outside Cloudflare.

**Variables.**

| Variable | Value | Why |
|---|---|---|
| `PORT` | `8787` | workerd listens on 8787; Railway healthchecks the port in `PORT` |
| `RAILWAY_RUN_UID` | `0` | the image runs as a non-root user, and Railway volumes are root-owned, so this lets workerd write `/data` |

Worker vars and secrets: put plain values under `vars` in `wrangler.jsonc`. workerd's Secrets Store (experimental) reads secrets from `WORKERD_SECRET_*` environment variables, so set those as Railway variables instead of committing them; `workerd serve -h` lists the binding fields.

**Upgrading workerd.** Change the tag in the first line of the Dockerfile (`FROM docker.io/cloudflare/workerd:VERSION`) and push. Versions are dates, and each release supports every older compatibility date, so an upgrade never breaks a Worker pinned to an earlier `compatibility_date`.

**Scaling.** Keep one replica: a volume belongs to one service, and each Durable Object must live in one place. workerd also has an experimental cluster mode where several instances share Durable Objects through an S3-compatible bucket. It needs a cluster key, a bucket and a private address per instance; see the workerd README before trying it.

**Troubleshooting.**

- Deploy fails with "Unknown field" in the logs: a `wrangler.jsonc` setting is not supported by workerd, or needs `--experimental`.
- `serve` refuses to start and mentions `.wrangler/state`: delete that folder from your repo. Never commit local state.
- Counter resets after a redeploy: check the volume is still mounted at `/data` and that `CMD` still passes `--data-dir=/data`.

**Security.** workerd is not a hardened sandbox. Only run code you trust.

## Why Deploy workerd on Railway?

Railway is a singular platform to deploy your infrastructure stack. Railway will host your infrastructure so you don't have to deal with configuration, while allowing you to vertically and horizontally scale it.

By deploying workerd on Railway, you are one step closer to supporting a complete full-stack application with minimal burden. Host your servers, databases, AI agents, and more on Railway.
