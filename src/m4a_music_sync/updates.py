"""New versions of the app, from the releases on GitHub."""

import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from dataclasses import dataclass
from importlib.metadata import version

REPOSITORY = "rodbv/m4a-music-sync"
# The address with "latest" leaves out the pre-releases.
RELEASES = f"https://api.github.com/repos/{REPOSITORY}/releases?per_page=10"
PAGE = f"https://github.com/{REPOSITORY}/releases"
FILES = f"{PAGE}/download/"


class UpdateFailed(Exception):
    pass


@dataclass(frozen=True)
class Update:
    version: str
    url: str
    sha256: str


def current_version():
    return version("m4a-music-sync")


def can_install():
    """Only the app from the Windows installer can update itself."""
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def find_update(current, open_url=urllib.request.urlopen):
    """The newest version, or None when this one is the newest or there is no internet."""
    try:
        with open_url(RELEASES, timeout=10) as response:
            releases = json.load(response)
        updates = [update for release in releases if (update := _update_in(release))]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    newest = max(updates, key=lambda update: _numbers(update.version), default=None)
    return newest if newest and _numbers(newest.version) > _numbers(current) else None


def _update_in(release):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", release["tag_name"]):
        return None
    for file in release["assets"]:
        kind, _, digest = (file.get("digest") or "").partition(":")
        url = file["browser_download_url"]
        if file["name"].endswith("-setup.exe") and kind == "sha256" and url.startswith(FILES):
            return Update(release["tag_name"][1:], url, digest)
    return None


def _numbers(value):
    return tuple(int(number) for number in value.split("."))


def download_update(update, file, report, cancelled, open_url=urllib.request.urlopen):
    """Save the installer in `file`. Return False if the user cancelled."""
    digest, done = hashlib.sha256(), 0
    try:
        with open_url(update.url, timeout=30) as response, open(file, "wb") as target:
            size = int(response.headers.get("Content-Length") or 0)
            while part := response.read(256 * 1024):
                if cancelled():
                    return False
                target.write(part)
                digest.update(part)
                done += len(part)
                report(done / size if size else 0)
    except (OSError, ValueError) as error:
        raise UpdateFailed(str(error)) from error
    if digest.hexdigest() != update.sha256:
        raise UpdateFailed("the file is not complete")
    return True


def start_installer(file):
    """Install over this version and open the app again. The app must close right after this."""
    # PyInstaller changes both for its own process, and the installer must not inherit them.
    ctypes.windll.kernel32.SetDllDirectoryW(None)
    environment = os.environ | {"PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([str(file), "/SILENT", "/SUPPRESSMSGBOXES", "/RELAUNCH=1"], env=environment)
