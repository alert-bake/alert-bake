#!/usr/bin/env python3
"""Fetch public GitHub profile and repository statistics into a static JSON file."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "github-stats.json"
API = "https://api.github.com"
USER = "alert-bake"
REPOSITORIES = {
    "Tessellate": "TessellateEngine/Tessellate",
    "TingleDoculate": "alert-bake/TingleDoculate",
}


def get_json(path: str) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Nitrous-Website-Stats/1.0",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"{API}{path}", headers=headers)
    try:
        with urlopen(request, timeout=20) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError) as error:
        raise RuntimeError(f"GitHub API request failed for {path}: {error}") from error


def main() -> int:
    user = get_json(f"/users/{USER}")
    repositories = {}

    for display_name, full_name in REPOSITORIES.items():
        repo = get_json(f"/repos/{full_name}")
        repositories[display_name] = {
            "full_name": full_name,
            "stars": int(repo["stargazers_count"]),
            "url": repo["html_url"],
        }

    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "followers": int(user["followers"]),
        "repositories": repositories,
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, sort_keys=True) + "\n"

    # Atomic replacement prevents the site from ever reading a half-written file.
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=OUTPUT.parent, delete=False
    ) as temporary:
        temporary.write(serialized)
        temporary_path = Path(temporary.name)

    temporary_path.replace(OUTPUT)
    print(f"Updated {OUTPUT.relative_to(ROOT)}")
    print(f"Followers: {payload['followers']}")
    for name, repo in repositories.items():
        print(f"{name}: {repo['stars']} stars")

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)
