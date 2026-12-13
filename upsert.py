#!/usr/bin/env python3
"""Write template.json to a Railway template and assert the read-back field by field.

    upsert.py test   -> throwaway test template in My Projects (id in template-id.test)
    upsert.py live   -> the Auromations template (id in template-id)

The first run for a target mints a fresh template UUID. Service/volume ids come
from template.json; the test template gets fresh ones so the two never collide.
"""
import json
import pathlib
import subprocess
import sys
import uuid

sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402

HERE = pathlib.Path(__file__).parent
WS = {"test": "d10da65a-297f-4ba4-8cef-2fa9bb45fdef", "live": "fc4796db-2c6c-4354-a564-d4a1d900af53"}
IDFILE = {"test": HERE / "template-id.test", "live": HERE / "template-id"}
NAME = {"test": "zz-workerd-test", "live": "workerd"}
REPO = "hmseeb/workerd-railway-template"


def strip_notes(x):
    if isinstance(x, dict):
        return {k: strip_notes(v) for k, v in x.items() if not k.startswith("$")}
    if isinstance(x, list):
        return [strip_notes(v) for v in x]
    return x


def icon_url():
    sha = subprocess.check_output(["gh", "api", f"repos/{REPO}/commits?path=assets/icon.svg&per_page=1",
                                   "--jq", ".[0].sha"], text=True).strip()
    return f"https://raw.githubusercontent.com/{REPO}/{sha}/assets/icon.svg"


def build(target):
    cfg = strip_notes(json.loads((HERE / "template.json").read_text()))
    icon = icon_url()
    if target == "test":  # fresh service/volume ids, same shape
        new = {}
        for sid, s in cfg["services"].items():
            nid = str(uuid.uuid4())
            s["volumeMounts"] = {nid: v for v in s["volumeMounts"].values()}
            new[nid] = s
        cfg["services"] = new
    for s in cfg["services"].values():
        if s.get("icon") == "@ICON":
            s["icon"] = icon
    return cfg, icon


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "test"
    idf = IDFILE[target]
    tid = idf.read_text().strip() if idf.exists() else str(uuid.uuid4())
    cfg, icon = build(target)
    if idf.exists() and target == "test":  # keep the ids already stored on the test template
        cur = rw.gql("query($id:String!){template(id:$id){serializedConfig}}", {"id": tid})["template"]["serializedConfig"]
        (old_sid,), (s,) = cur["services"].keys(), cfg["services"].values()
        s["volumeMounts"] = {old_sid: v for v in s["volumeMounts"].values()}
        cfg["services"] = {old_sid: s}
    saved = rw.gql("""mutation($id:String!,$input:TemplateUpsertConfigInput!){
                        templateUpsertConfig(id:$id,input:$input){id code}}""",
                   {"id": tid, "input": {"name": NAME[target], "workspaceId": WS[target],
                                         "serializedConfig": cfg, "canvasConfig": {}}},
                   internal=True)["templateUpsertConfig"]
    idf.write_text(saved["id"] + "\n")
    print("saved", saved, "icon", icon)
    back = rw.gql("query($id:String!){template(id:$id){id code serializedConfig}}", {"id": saved["id"]})["template"]
    bad = []
    for k, w in cfg["services"].items():
        g = back["serializedConfig"]["services"].get(k)
        if not g:
            bad.append(f"service {k} missing")
            continue
        for f in ("name", "icon"):
            if g.get(f) != w.get(f):
                bad.append(f"{f} {g.get(f)!r}")
        if g["source"].get("repo") != w["source"]["repo"]:
            bad.append(f"repo {g['source']}")
        for vk, vv in w["variables"].items():
            if (g["variables"].get(vk) or {}).get("defaultValue") != vv["defaultValue"]:
                bad.append(f"{vk} = {(g['variables'].get(vk) or {}).get('defaultValue')!r}")
        for f in ("healthcheckPath", "restartPolicyType", "startCommand"):
            if (g.get("deploy") or {}).get(f) != w["deploy"].get(f):
                bad.append(f"deploy.{f} = {(g.get('deploy') or {}).get(f)!r}")
        if g.get("networking") != w.get("networking"):
            bad.append(f"networking {g.get('networking')}")
        if g.get("volumeMounts") != w.get("volumeMounts"):
            bad.append(f"volumeMounts {g.get('volumeMounts')}")
    print("\n".join(bad) or f"read-back verified: code={back['code']}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
