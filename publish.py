#!/usr/bin/env python3
"""Publish the live template (template-id) with TEMPLATE_OVERVIEW.md as the listing, set the icon,
and verify slug, readme and image."""
import pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402
HERE = pathlib.Path(__file__).parent
WS = "fc4796db-2c6c-4354-a564-d4a1d900af53"
NAME = "workerd"
DESC = "Self-host Cloudflare Workers and Durable Objects with the workerd runtime"
assert len(DESC) <= 75 and "—" not in DESC
tid = (HERE / "template-id").read_text().strip()
readme = (HERE / "TEMPLATE_OVERVIEW.md").read_text()
sha = subprocess.check_output(["gh", "api", "repos/hmseeb/workerd-railway-template/commits?path=assets/icon.svg&per_page=1", "--jq", ".[0].sha"], text=True).strip()
icon = f"https://raw.githubusercontent.com/hmseeb/workerd-railway-template/{sha}/assets/icon.svg"
rw.gql("""mutation($id:String!,$input:TemplateUpsertSettingsInput!){templateUpsertSettings(id:$id,input:$input){id}}""",
       {"id": tid, "input": {"workspaceId": WS, "name": NAME, "image": icon, "description": DESC}}, internal=True)
if "--settings-only" not in sys.argv:
    out = rw.gql("""mutation($id:String!,$input:TemplatePublishInput!){templatePublish(id:$id,input:$input){id code status}}""",
                 {"id": tid, "input": {"category": "Starters", "description": DESC, "readme": readme, "workspaceId": WS, "image": icon}})
    print("published", out)
t = rw.gql("query($id:String!){template(id:$id){code name status description image readme isApproved}}", {"id": tid})["template"]
print({k: t[k] for k in ("code", "name", "status", "description", "image", "isApproved")})
print("readme matches file:", t["readme"].strip() == readme.strip())
if t["readme"].strip() != readme.strip():
    import difflib
    print("".join(list(difflib.unified_diff(readme.splitlines(1), t["readme"].splitlines(1)))[:40]))
