"""Prepare the monthly version: the last release with the newest yt-dlp. GitHub Actions runs it.

It checks out the tag of the release, so changes in main that are not released stay out.
"""

import json
import os
import re
import subprocess
from pathlib import Path

NEWEST = ("yt-dlp", "yt-dlp-ejs", "ytmusicapi")


def run(*command):
    done = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8")
    return done.stdout.strip()


def next_version(tags):
    """The last release, and the number of the next one."""
    numbers = [
        tuple(map(int, tag[1:].split("."))) for tag in tags if re.fullmatch(r"v\d+\.\d+\.\d+", tag)
    ]
    major, minor, patch = max(numbers)
    return f"v{major}.{minor}.{patch}", f"{major}.{minor}.{patch + 1}"


def packages(lock):
    """Versions of the packages that change with YouTube."""
    found = re.findall(r'name = "([^"]+)"\nversion = "([^"]+)"', lock)
    return {name: version for name, version in found if name in NEWEST}


def main():
    releases = json.loads(run("gh", "release", "list", "--limit", "100", "--json", "tagName"))
    last, version = next_version([release["tagName"] for release in releases])
    run("git", "checkout", "--force", last)
    # The lock of a monthly release is only in its files, because it has no commit.
    assets = json.loads(run("gh", "release", "view", last, "--json", "assets"))["assets"]
    if any(asset["name"] == "uv.lock" for asset in assets):
        run("gh", "release", "download", last, "--pattern", "uv.lock", "--clobber")
    before = packages(Path("uv.lock").read_text("utf-8"))
    run("uv", "lock", *(f"--upgrade-package={name}" for name in NEWEST))
    after = packages(Path("uv.lock").read_text("utf-8"))
    needed = "yes" if after != before else "no"
    if needed == "yes":
        run("uv", "version", version, "--no-sync")
    print(f"{last}: {before} -> {after}, new version needed: {needed}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        output.write(f"needed={needed}\nbase={last}\n")


if __name__ == "__main__":
    main()
