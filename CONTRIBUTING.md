# Contributing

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
| `links.py`, `youtube.py`, `song.py` | find the video, download it, and find the right names |
| `sync.py`, `player.py`, `session.py` | skip owned songs, copy the new ones to the player |
| `cli.py`, `screen.py` | the terminal version |
| `window/view_model.py` | what the window shows |
| `window/controller.py`, `window/sound.py` | the work, in other threads |
| `window/skins/` | the looks of the window |

A skin only draws the view model. To add one, write a subclass of `Skin` and register it in
`window/skins/__init__.py`. The tests then run on it too.

## Try the window without changing your own settings

```
uv run m4a-music-sync-window --settings-folder /tmp/m4a-test
```

Choose any two empty folders in `Opções`. One of them takes the place of the player.

## Update the pictures of the README

```
uv run python scripts/make_previews.py
```

The songs in the pictures are invented. Do not commit pictures with real album covers.

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org), for example
`feat(window): add a volume control`. Tests go in the same commit as the change.
