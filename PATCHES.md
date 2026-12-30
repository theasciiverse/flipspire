# Changes from upstream

This is the Asciiverse packaging of [Flipspire](https://github.com/Greenisus1/flipspire)
by Greenisus1, solo pinball in Python with curses (MIT, `LICENSE`). Upstream is `main` at
e7394b6 (October 19, 2026), version 1.1.0 by its `app-version.json`, untagged. The
`asciiverse` branch carries the changes below. The look, the idea and the keys are the
original's.

## The tables

In the original no ball could score: every launch was the same and ended between the
flippers, a flipper gave each ball one fixed speed, and a ball could tremble between
the resting flippers for ever.

- Physics: small even steps, real bounces, flippers that swing and pass on the speed of
  the spot that is hit, bumpers that push, slow balls that roll.
- Table: a launch lane with a gate, sloping corners, the three bumpers close together in a
  triangle and as large as they are drawn, side lanes, a smaller gap between the flippers.
- Plunger: Up pulls, Up lets go; the bar shows how hard.
- All four targets give 1000 more. A ball lost early comes back once.
- Fits 80x24.
- Seven more tables, all ours: The Print Shop, The Brickyard, The Clock Tower, The
  Carousel, Moon Base, Thunderstorm, and Upstairs, Downstairs. A menu to choose from, in
  which the chosen table plays by itself; T goes back to it. Each table keeps its own best
  score; the first one's stays where upstream has it in the file.
- The code is in `physics.py` (upstream's table and the ball), `tables.py`, `screen.py` and
  `bot.py`; `play_bots.py` plays whole games without a screen, to judge the tables.

## Code

- **Windows** (`wincurses.py`, new): Python has no curses there. The `windows-curses`
  package has no build for ARM64 (2.4.2 has x86 and x86-64 only), and one way for both
  is easier to trust than two. The game needs little of curses, so `wincurses.py` does
  that part itself: escape codes for the picture, only what changed, on the alternate
  screen; keys straight from the console through `ctypes`. (`msvcrt` can't tell an arrow
  key from the letter à.) Linux and macOS keep the real curses. `test_edition.py` plays
  both on Linux and compares every cell, and checks that `wincurses.py` has every name
  the game uses.
- **Esc quits at once** (`terminal.py`, new): ncurses waits a second for the rest of an
  arrow key, now 0.05 seconds. An `ESCDELAY` in the environment still counts.
- **A closed terminal ends the game** (`terminal.py`), also where the hangup signal is
  ignored; there it drew on without end, as fast as it could. After SIGTERM the
  terminal is put in order.
- **UTF-8 and terminals** (`terminal.py`): box lines also come out where no language is
  set (`LANG=C`). The ncurses in the archive also looks in the folders where Debian and
  others keep their terminals.
- **Records** (`flipspire.py`): saving works on Windows, which has no `O_NOFOLLOW`; before,
  the end of the first game would have ended the program there. They are no longer read
  from disk in every frame. Only a records file that is a link itself is refused, no longer one
  in a folder reached through a link, which is normal on macOS and some Linux systems.
- **Records folder** (`session.py`, new): `$XDG_DATA_HOME` counts, macOS and Windows use
  their own places. On Linux it is upstream's `~/.local/share/flipspire`.
- **Translations** (`pi18n.py`): a pack or language file that is damaged, or a text with an
  unknown `{name}` in it, no longer ends the game; files are read as UTF-8 everywhere. It
  still reads only `~/pi-translations` (or `$PI18N_DIR`). Upstream's packs don't have the
  texts we added, which stay English.
- **Options** (`session.py`): `--help`, `--version`.
- **Session log** (`session.py`): `LOG_LEVEL=info flipspire 2>flipspire.log` has launches,
  scores and lost balls; `debug` adds keys and the table four times a second, `trace` the
  table in every frame.

The game makes no sound, opens no connections and looks for no updates.

## Packaging

- `asciiverse/build.sh`, `asciiverse/build-linux.sh`, `asciiverse/LICENSE-ncurses.txt` (new):
  compile the game with Nuitka into a folder that needs no Python. On Linux ncurses (the
  wide one, for UTF-8) comes along. `asciiverse/measure.py` (new) measures size and start.
- `.github/workflows/asciiverse-release.yml` (new): av archives for Linux, macOS and
  Windows, on x86-64 and ARM64, plus SHA256SUMS, on a `*-av.*` tag. Each build plays a
  whole game before it is packed. What players read about a version is in
  `asciiverse/news/<tag>.md`; without it there is no release.
- `.github/workflows/asciiverse-smoke.yml`, `asciiverse/smoke-local.py`,
  `asciiverse/play-check.py`, `asciiverse/player.py` (new): hub's smoke test against
  this repo's own release, then a whole game by script.
- `asciiverse/record-preview.py` (new): the catalog preview.
- `asciiverse/flipspire.toml`, `.md`, `.cast` (new): the catalog manifest, store page and
  preview.
- `README.md` is ours, upstream's is `README.upstream.md`; `test_edition.py`, `test_tables.py`,
  `CLAUDE.md`, `PATCHES.md` and `.gitignore` are new. Upstream's compiled `__pycache__` files are gone.
- `app-store.sh` and `app-version.json`, for upstream's own app store on the Raspberry Pi,
  stay in the repository and are not in the archives.
