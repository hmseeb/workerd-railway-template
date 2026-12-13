#!/usr/bin/env python3
"""Deploy a template into a FRESH My Projects project, as the Deploy button does.

    deploy_as_stranger.py <template-id>
Prints the new projectId. No prompted variables in this template.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402

MY_PROJECTS = "d10da65a-297f-4ba4-8cef-2fa9bb45fdef"
tid = sys.argv[1]
cfg = rw.gql("query($id:String!){template(id:$id){serializedConfig}}", {"id": tid})["template"]["serializedConfig"]
out = rw.gql("""mutation($input:TemplateDeployV2Input!){templateDeployV2(input:$input){projectId workflowId}}""",
             {"input": {"templateId": tid, "workspaceId": MY_PROJECTS, "serializedConfig": cfg}})
print(out["templateDeployV2"])
