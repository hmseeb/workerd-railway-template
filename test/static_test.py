#!/usr/bin/env python3
"""Static contract for the workerd Railway template. No docker, no network.

Run: python3 test/static_test.py
The live behaviour (build, serve, Durable Object count surviving a restart on a
volume) is checked by .github/workflows/contract.yml on a GitHub runner and by
the Railway stranger deploy.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "1.20261210.1"
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def read(p):
    with open(os.path.join(ROOT, p)) as f:
        return f.read()


def jsonc(text):
    # strip // line comments (no "//" appears inside strings in our config)
    return json.loads(re.sub(r"(?m)^\s*//.*$", "", text))


# Dockerfile: official image pinned to an exact release, no RUN (image has no shell),
# no ENTRYPOINT override, data dir on the volume.
d = "\n".join(l for l in read("Dockerfile").splitlines() if not l.lstrip().startswith("#"))
check(f"FROM docker.io/cloudflare/workerd:{VERSION}" in d, f"Dockerfile must pin cloudflare/workerd:{VERSION}")
check("RUN " not in d, "Dockerfile must not RUN anything: the image has no shell")
check("ENTRYPOINT" not in d, "keep upstream ENTRYPOINT (workerd serve /app --socket-addr=http=*:8787)")
check('CMD ["--data-dir=/data"]' in d, "CMD must append --data-dir=/data so state lands on the volume")

# Wrangler project
w = jsonc(read("wrangler.jsonc"))
check(w.get("no_bundle") is True, "wrangler.jsonc needs no_bundle: true (image has no esbuild)")
check(w.get("main") == "src/index.js", "main must be src/index.js")
b = w.get("durable_objects", {}).get("bindings", [])
check(any(x.get("class_name") == "Counter" for x in b), "Counter Durable Object binding missing")
check(any("Counter" in m.get("new_sqlite_classes", []) for m in w.get("migrations", [])), "Counter must be a SQLite class migration")

# Starter Worker: health route, counter, and no outbound fetch (policy: the starter
# must never relay traffic to third parties).
js = read("src/index.js")
check("/health" in js, "starter Worker needs a /health route for the Railway healthcheck")
check("export class Counter" in js, "starter Worker must export the Counter Durable Object")
check(re.search(r"\bfetch\(\s*(request\.url|url|new URL|`|['\"]https?://)", js) is None,
      "starter Worker must not fetch() outbound URLs")

# railway.json travels with an ejected repo
r = json.loads(read("railway.json"))
check(r["build"]["builder"] == "DOCKERFILE", "railway.json builder must be DOCKERFILE")
check(r["deploy"].get("healthcheckPath") == "/health", "railway.json healthcheckPath must be /health")

# Template build sheet
t = json.loads(read("template.json"))
(svc,) = [v for k, v in t["services"].items()]
check(svc["source"].get("repo") == "https://github.com/hmseeb/workerd-railway-template", "service must build from the public template repo")
v = svc["variables"]
check(v.get("PORT", {}).get("defaultValue") == "8787", "PORT must be pinned to 8787 (workerd ignores PORT)")
check(v.get("RAILWAY_RUN_UID", {}).get("defaultValue") == "0", "RAILWAY_RUN_UID=0 so the non-root image can write the root-owned volume")
check(list(svc["networking"]["serviceDomains"].values()) == [{"port": 8787}], "public domain must target 8787")
check([m["mountPath"] for m in svc["volumeMounts"].values()] == ["/data"], "volume must mount at /data")
check(svc["deploy"].get("startCommand") in (None, ""), "no start command: Railway would discard the image ENTRYPOINT")
check(svc["deploy"].get("healthcheckPath") == "/health", "template healthcheck must be /health")

# Listing copy rules
for f in ("TEMPLATE_OVERVIEW.md", "README.md"):
    check("—" not in read(f), f"{f} contains an em dash")
# Railway's readme sanitizer strips <...> even inside backticks (publish.md)
check(re.search(r"<[A-Za-z][^>]*>", read("TEMPLATE_OVERVIEW.md")) is None, "TEMPLATE_OVERVIEW.md must not contain <tags>")

if fails:
    print("FAIL")
    for m in fails:
        print(" -", m)
    sys.exit(1)
print("PASS")
