#!/usr/bin/env python3
"""Service, latest deployment status, domain, and volume for a project.

    status.py <projectId>
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402

pid = sys.argv[1]
p = rw.gql("""query($id:String!){project(id:$id){name environments{edges{node{id name}}}
  services{edges{node{id name serviceInstances{edges{node{environmentId domains{serviceDomains{domain targetPort}}
  latestDeployment{id status createdAt}}}}}}}
  volumes{edges{node{name volumeInstances{edges{node{mountPath serviceId}}}}}}}}""", {"id": pid})["project"]
print("project", p["name"])
for s in p["services"]["edges"]:
    for i in s["node"]["serviceInstances"]["edges"]:
        n = i["node"]
        d = n["latestDeployment"] or {}
        doms = [(x["domain"], x["targetPort"]) for x in n["domains"]["serviceDomains"]]
        print(s["node"]["name"], s["node"]["id"], d.get("status"), d.get("id"), doms)
for v in p["volumes"]["edges"]:
    print("volume", v["node"]["name"], [(x["node"]["mountPath"]) for x in v["node"]["volumeInstances"]["edges"]])
