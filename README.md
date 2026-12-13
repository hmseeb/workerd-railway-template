# workerd on Railway

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/deploy/workerd)

Run [workerd](https://github.com/cloudflare/workerd), the open source runtime
behind Cloudflare Workers, on Railway. The template builds this repo: a
Dockerfile on top of the official `docker.io/cloudflare/workerd` image plus a
starter Wrangler project with a SQLite-backed Durable Object.

## What you get

- `Dockerfile`: `FROM docker.io/cloudflare/workerd:1.20261210.1`, copies the
  project to `/app`, and appends `--data-dir=/data` to the image's
  `workerd serve /app` entrypoint
- `wrangler.jsonc` and `src/index.js`: a Worker with a visit counter in a
  Durable Object, `/api/count`, and `/health`
- `railway.json`: Dockerfile builder, `/health` healthcheck
- a volume at `/data` (added by the template) for Durable Objects, KV, D1,
  queues, workflows and cron state

## Make it yours

1. Deploy the template, open the URL, refresh: the counter goes up.
2. In the Railway service settings, **Eject** to copy this repo to your account.
3. Replace `src/` and `wrangler.jsonc` with your Worker, keep
   `"no_bundle": true` (the image has no esbuild), and push.

Experimental bindings (KV, D1, R2, Queues, Workflows, Cron Triggers, static
assets) need `"--experimental"` added to `CMD` in the Dockerfile.

## Template variables

| Variable | Value | Why |
|---|---|---|
| `PORT` | `8787` | workerd listens on 8787; Railway healthchecks `PORT` |
| `RAILWAY_RUN_UID` | `0` | image user is 65532 and Railway volumes are root-owned |

## Maintainers

- `template.json` is the build sheet; `upsert.py` writes it to Railway.
- `python3 test/static_test.py` checks the files. `test/contract.sh` (CI only,
  `.github/workflows/contract.yml`) builds the image and checks dual-stack
  listening plus Durable Object state surviving a restart on a root-owned volume.
- Upgrade: bump the `FROM` tag and `VERSION` in `test/static_test.py`.
