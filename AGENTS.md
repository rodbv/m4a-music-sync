# Instructions for AI agents

This app copies songs to a real music player that somebody uses every day. The person who asks you
for a change may be a child and new to programming. Answer in the language of that person, in
plain words, and explain each Git term the first time you use it.

Everything you do must be **reversible**: the person can always return to the version that worked.

## Every change, in this order

1. **Start clean.** Run `git status` and `git branch`. If there are changes that are not saved, show
   them and commit them on their own branch, never on `main`. To continue an earlier idea, run
   `git switch` to its branch and go to step 2. For a new idea:

   ```
   git switch main
   git pull --ff-only
   uv sync
   uv run pre-commit install
   git switch -c feat/short-name
   ```

   Done when `git status` shows the new branch and no changes.
2. **Agree on the plan.** Say what the person will see in the app, which files change, and what can
   go wrong. If the idea is large, propose the smallest part that is already useful. Done when the
   person says yes.
3. **Build one part at a time**, each with a test. Read [CONTRIBUTING.md](CONTRIBUTING.md) first: it
   says where each kind of code goes.
4. **Check.** Run `uv run pytest`, `uv run ruff check` and `uv run ruff format --check`. Done when
   all three pass. If a test of another feature fails, the change broke that feature: fix the
   change and keep the test.
5. **Show it.** Run `uv run python scripts/try_window.py` and tell the person what to click. Done
   when the person saw it work.
6. **Save.** Commit each part that works, so there is always a near point to return to. The message
   format is in CONTRIBUTING.md.
7. **Propose it.** With the person's agreement, run `git push -u origin HEAD` and open a pull request
   that says what changed and how it was tested. The owner of the repository reviews and merges it.
   Your work ends at the pull request.

## Protect the songs

- Try the app with `uv run python scripts/try_window.py`. It uses the folders `test-data/pc` and
  `test-data/player`, which Git ignores. Any other way to open the app can suggest the real player.
  In this window, leave the folders in `Opções` as they are.
  Take the real player out of the USB port before a test.
- Use the real player only when the person asks for it, after the tests pass, and after a copy of its
  `Music` folder and its `.m3u` files is on the PC.
- Code that deletes, renames or changes songs needs three things: a question to the user in the app,
  a way to undo it, and a test that shows that the other songs stay the same.
- Playlists (`.m3u`) contain the path of each song. A song that changes its name or folder must also
  change in every playlist.

## Ask the person first

Stop, explain the effect, and wait for a yes before you:

- delete a file that you did not create in this session;
- add a dependency, or change `pyproject.toml` or `.github/`;
- install a program on the computer or change a setting of the system;
- send anything to the internet, except for the branch of step 7.

Passwords, keys, real names, private folders and songs stay out of the code, the commits and the pull
request.

## Return to a version that worked

Say which command you will run and what it does. First commit all work on its own branch, even if it
is not ready (`chore: save unfinished work`). Then nothing is lost. If the ruff check refuses
unfinished code, set the environment variable `SKIP=ruff-check,ruff-format` for that one commit.

| Situation | Command |
|---|---|
| See the app as it was before the change | `git switch main` |
| Return to the change | `git switch feat/short-name` |
| Undo one commit | `git revert --no-edit COMMIT` |
| Undo a change that is already in `main` | the same command on a new branch, and a pull request. For a merge commit, add `-m 1` |
| Give up on an idea | `git switch main`, and leave the branch where it is |

Commits that exist stay as they are: a mistake gets a new commit. For this reason `git reset --hard`,
`git clean`, `git push --force`, `git commit --no-verify` and the deletion of branches are only for
the owner of the repository.

## Facts about the player that the code does not show

Tested on an innioasis M2:

- Its menus use the tags of the songs, not the folders. `Artists` always opens a list of albums.
- `All Songs` is easier to use with the artist first, so a file is called `Artist - Title.m4a`.
- Covers must be JPEG with 4:2:0 color. Others do not appear.
- YouTube refuses downloads that come too fast. The wait between requests in `youtube.py` must stay.
