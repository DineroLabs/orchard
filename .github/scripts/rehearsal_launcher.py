"""Start a maintained rehearsal once stable Core v8.2.9 has been published."""
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlencode

ORCHARD = "repos/DineroLabs/orchard"
BRANCH = "maint/0.16.x"
WORKFLOW = "dinero-shielded-qualification.yml"


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))


def pages(path):
    return json.loads(subprocess.check_output(["gh", "api", "--paginate", "--slurp", path], text=True))


def publication(releases):
    return next((r["published_at"] for page in releases for r in page
                 if r["tag_name"] == "v8.2.9" and r["published_at"] and not r["draft"] and not r["prerelease"]), None)


def launch(event, published):
    if not published:
        return False
    if event == "workflow_dispatch":
        return True
    revision = api(f"{ORCHARD}/git/ref/heads/{BRANCH}")["object"]["sha"]
    query = urlencode(dict(branch=BRANCH, head_sha=revision, created=">=" + published, per_page=100))
    for page in pages(f"{ORCHARD}/actions/workflows/{WORKFLOW}/runs?{query}"):
        for run in page["workflow_runs"]:
            if run["event"] not in ("push", "workflow_dispatch"):
                continue
            if run["status"] != "completed":
                return False
            if run["conclusion"] == "success":
                jobs = pages(f"{ORCHARD}/actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs?per_page=100")
                if any(j["name"] == "rehearsal" and j["conclusion"] == "success" for p in jobs for j in p["jobs"]):
                    return False
    return True


if __name__ == "__main__":
    published = publication(pages("repos/DineroLabs/dinero-v8/releases?per_page=100"))
    dispatch = launch(os.environ["GITHUB_EVENT_NAME"], published)
    print(f"Core v8.2.9 publication: {published}; dispatch {BRANCH}: {dispatch}")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as out:
        print(f"dispatch={str(dispatch).lower()}", file=out)
