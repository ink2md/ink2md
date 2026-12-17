"""Review GitHub metadata only. Never run or display contributor input."""

import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

OWNER = 70204774
ROOT = "https://api.github.com/repos/ink2md/ink2md"
CLA = (
    "I agree to the ink2md Contributor License Agreement v1.0 for my contributions "
    "to this pull request, including proprietary sublicensing."
)


def api(path, payload=None):
    request = Request(
        ROOT + path,
        headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "Content-Type": "application/json",
        },
        data=json.dumps(payload).encode() if payload else None,
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def pages(path):
    for number in range(1, 101):
        batch = api(f"{path}?per_page=100&page={number}")
        yield from batch
        if len(batch) < 100:
            return
    raise ValueError("Too many records for automatic review")


def evaluate(pr, commits, comments, issue):
    if not commits or len(commits) != pr["commits"] or commits[-1]["sha"] != pr["head"]["sha"]:
        return "Incomplete commit list. Check the latest revision."
    authors = {pr["user"]["id"]}
    for commit in commits:
        author = commit["author"]
        if not author or author["type"] != "User":
            return "Link every commit author to a GitHub user account."
        authors.add(author["id"])
        for line in commit["commit"]["message"].splitlines():
            if re.match(r"(?i)^\s*co-authored-by\s*:", line):
                match = re.fullmatch(
                    r"(?i).*<(\d+)\+[^@<> ]+@users\.noreply\.github\.com>\s*", line
                )
                if not match:
                    return "Use GitHub ID-based noreply addresses for co-authors."
                authors.add(int(match[1]))
    authors.discard(OWNER)
    if not authors:
        return None
    if not issue or "pull_request" in issue:
        return "Link a project issue with a standalone Closes #123 line."
    statements = {(c["user"]["id"], c["body"].strip()) for c in comments if c.get("user")}
    if any((author, CLA) not in statements for author in authors):
        return "Each external contributor must comment the CLA v1.0 statement."
    approval = f"/approve #{issue['number']} {pr['head']['sha']}"
    if (OWNER, approval) not in statements:
        return "Awaiting owner approval of this issue and commit."
    return None


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    number = int((event.get("pull_request") or event["issue"])["number"])
    pr = api(f"/pulls/{number}")
    if pr["state"] != "open" or pr["base"]["ref"] != "main":
        return
    sha = pr["head"]["sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Unexpected commit ID")

    def status(state, description):
        api(
            f"/statuses/{sha}",
            {"context": "ink2md/contributions", "state": state, "description": description},
        )

    status("pending", "Checking the contribution agreement and owner approval.")
    try:
        links = re.findall(r"(?im)^Closes #([1-9][0-9]{0,9})[ \t]*\r?$", pr["body"] or "")
        issue = api(f"/issues/{links[0]}") if len(links) == 1 else None
        problem = evaluate(
            pr,
            list(pages(f"/pulls/{number}/commits")),
            list(pages(f"/issues/{number}/comments")),
            issue,
        )
    except Exception:
        status("error", "Could not verify the contribution. Check the issue and rerun.")
        raise
    status("failure" if problem else "success", problem or "Contribution checks passed.")
    if problem:
        raise SystemExit(problem)


if __name__ == "__main__":
    main()
