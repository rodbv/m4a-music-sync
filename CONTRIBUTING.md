# Contributing

If you work with an AI agent, it follows [AGENTS.md](AGENTS.md). Gemini CLI and Claude Code read that
file when they start in this folder.

## Set up

Install [uv](https://docs.astral.sh/uv/), FFmpeg, and Deno or Node.js. Then:

```
uv sync
uv run pre-commit install
uv run pytest
```

The tests do not use the network, a sound card or a player.

## Where things are

| Path | Content |
|---|---|
| `youtube.py`, `song.py` | find the video, download it, and find the right names |
| `naming.py` | how songs and files are called, and how two names are compared |
| `library.py`, `storage.py`, `settings.py` | the songs on a disk, and the data files |
| `sync.py`, `player.py`, `session.py` | skip owned songs, copy the new ones to the player |
| `drives.py` | USB drives, with all the code for Windows and Linux |
| `states.py` | the stages of a run and the states of a song |
| `window/view_model.py` | what the window shows |
| `window/controller.py`, `window/workers.py`, `window/sound.py` | the work, in other threads |
| `window/skins/` | the looks of the window |

Modules outside `window/` never import from it, so they can be tested without a window.

- **New look:** write a subclass of `Skin` and register it in `window/skins/__init__.py`. A skin
  chooses colors, fonts and shapes. `Skin` decides the positions, which are the same in all of
  them. The tests then run on it too.
- **New slow work:** write a subclass of `Worker` in `window/workers.py`, and start it from a method
  of `Controller`. Only `Controller` changes the view model, never the worker.

## Try the window without changing your own settings

```
uv run python scripts/try_window.py
```

It uses the folders `test-data/pc` and `test-data/player`. Git ignores `test-data`.

## Update the pictures of the README

```
uv run python scripts/make_previews.py
```

The songs in the pictures are invented. Do not commit pictures with real album covers.

## Make a release

1. Change the version with `uv version 0.2.0`, or the number that comes next, and merge it.
   Look at the releases first: on the third day of each month, GitHub can publish the last release
   again with the newest yt-dlp, and that version takes the next number.
2. Create the tag on `main`: `git tag v0.2.0`, then `git push origin v0.2.0`.

GitHub then builds the Windows installer, installs it, checks the installed program and publishes it
as a pre-release. The files are in `packaging/`. A pull request that changes them also builds the
installer, as a file of the workflow run.

To try the package on your own system:

```
uv run --group packaging pyinstaller --noconfirm packaging/app.spec
```

Then check it. With the id of a video, the check also downloads that song. GitHub does not try a download,
because YouTube often refuses servers.

```
dist/m4a-music-sync/m4a-music-sync --self-check check.txt jNQXAC9IVRw
```

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org), for example
`feat(window): add a volume control`. Tests go in the same commit as the change.
