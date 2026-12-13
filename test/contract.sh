#!/bin/sh
# Runtime contract for the workerd Railway image. Runs in CI only (never on a dev laptop):
#   sh test/contract.sh <image>
# 1. Run as root (RAILWAY_RUN_UID=0 on Railway) with a root-owned volume at /data that
#    contains lost+found, like a fresh Railway volume.
# 2. /health answers 200 "ok" over IPv4 and over IPv6 inside the container network.
# 3. POST /api/count increments; after a container restart on the same volume, the
#    count carries on.
set -eu
image=$1
name=workerd-contract-$$
vol=workerd-contract-vol-$$
cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; docker volume rm -f "$vol" >/dev/null 2>&1 || true; }
trap cleanup EXIT

docker volume create "$vol" >/dev/null
# Make the volume root-owned with a lost+found, like Railway's.
docker run --rm -v "$vol:/v" busybox sh -c 'mkdir -p /v/lost+found && chown -R 0:0 /v && chmod 755 /v'

start() {
  docker run -d --name "$name" --user 0:0 -e PORT=8787 -v "$vol:/data" "$image" >/dev/null
  i=0
  until docker run --rm --network container:"$name" curlimages/curl -fsS --max-time 3 http://127.0.0.1:8787/health >/dev/null 2>&1; do
    i=$((i + 1))
    if [ "$i" -ge 30 ]; then docker logs "$name"; echo "no /health after 30s" >&2; exit 1; fi
    sleep 1
  done
}
curl_in() { docker run --rm --network container:"$name" curlimages/curl -fsS --max-time 5 "$@"; }

start
test "$(curl_in http://127.0.0.1:8787/health)" = "ok" || { echo "v4 /health failed" >&2; exit 1; }
test "$(curl_in -g 'http://[::1]:8787/health')" = "ok" || { echo "v6 /health failed: workerd not listening on IPv6" >&2; docker logs "$name"; exit 1; }
echo "health ok on IPv4 and IPv6"

curl_in -X POST http://127.0.0.1:8787/api/count >/dev/null
c=$(curl_in -X POST http://127.0.0.1:8787/api/count)
echo "before restart: $c"
test "$c" = '{"count":2}' || { echo "expected count 2, got $c" >&2; docker logs "$name"; exit 1; }

docker rm -f "$name" >/dev/null
start
c=$(curl_in http://127.0.0.1:8787/api/count)
echo "after restart: $c"
test "$c" = '{"count":2}' || { echo "count did not survive restart: $c" >&2; exit 1; }

page=$(curl_in http://127.0.0.1:8787/)
echo "$page" | grep -q '<p class="count">3</p>' || { echo "home page did not increment to 3" >&2; exit 1; }
echo "PASS: served, dual-stack, Durable Object state persisted on the volume"
