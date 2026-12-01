"""Refresh the "Recently updated" list in README.md.

Replaces everything between the RECENT_REPOS markers with the user's most
recently pushed public repositories (forks and the profile repo excluded).
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

USER = os.environ.get("GH_USER", "theayushgodara")
COUNT = 5
README = Path(__file__).resolve().parent.parent / "README.md"
START = "<!-- RECENT_REPOS:START -->"
END = "<!-- RECENT_REPOS:END -->"


def fetch_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=30&type=owner"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def render(repos: list[dict]) -> str:
    rows = []
    for repo in repos:
        if repo["fork"] or repo["name"].lower() == USER.lower():
            continue
        pushed = datetime.strptime(repo["pushed_at"], "%Y-%m-%dT%H:%M:%SZ")
        desc = (repo.get("description") or "").replace("|", "\\|").strip()
        lang = repo.get("language") or "—"
        rows.append(
            f"| [{repo['name']}]({repo['html_url']}) | {desc} | {lang} | {pushed:%d %b %Y} |"
        )
        if len(rows) == COUNT:
            break
    header = "| Project | Description | Language | Last update |\n|---|---|---|---|"
    return "\n".join([header, *rows])


def main() -> None:
    text = README.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(text):
        raise SystemExit("Markers not found in README.md")
    table = render(fetch_repos())
    new = pattern.sub(lambda _: f"{START}\n{table}\n{END}", text)
    README.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()
