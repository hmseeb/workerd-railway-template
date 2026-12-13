# workerd on Railway: the official Cloudflare image plus a starter Wrangler project.
#
# The base image is distroless (no shell), runs as UID 65532, and its ENTRYPOINT is
#   workerd serve /app --socket-addr=http=*:8787
# CMD is appended to that entrypoint, so state (Durable Objects, KV, D1, queues,
# crons) is kept under /data, where the Railway template mounts a volume.
#
# Edit wrangler.jsonc and src/ in your copy of this repo and push: Railway rebuilds.
# Bump the tag below to upgrade workerd: https://hub.docker.com/r/cloudflare/workerd/tags
FROM docker.io/cloudflare/workerd:1.20261210.1

COPY wrangler.jsonc /app/wrangler.jsonc
COPY src/ /app/src/

EXPOSE 8787
CMD ["--data-dir=/data"]
