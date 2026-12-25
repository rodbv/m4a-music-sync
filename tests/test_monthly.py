import runpy
from pathlib import Path

MONTHLY = runpy.run_path(str(Path(__file__).parent.parent / "packaging" / "monthly.py"))


def test_next_version_follows_the_highest_release():
    tags = ["v0.10.2", "v0.9.9", "v0.10.0", "nightly"]
    assert MONTHLY["next_version"](tags) == ("v0.10.2", "0.10.3")


def test_only_the_packages_of_youtube_decide():
    lock = 'name = "yt-dlp"\nversion = "2026.12.1"\n\nname = "ruff"\nversion = "1.0"\n'
    assert MONTHLY["packages"](lock) == {"yt-dlp": "2026.12.1"}
