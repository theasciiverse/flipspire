# Flipspire (Asciiverse packaging)

Greenisus1's solo pinball (Python, curses, MIT), packaged for the Asciiverse catalog (id
and binary `flipspire`, kind `game`, genre `pinball`), with our own physics and
seven tables of ours.
Not our code: keep our changes listed in PATCHES.md.

- `upstream` is github.com/Greenisus1/flipspire (branch `main`, no tags); ours is branch
  `asciiverse`.
- Run: `python3 flipspire.py`. Tests: `python3 -m unittest test_flipperduet test_tables test_edition`
  (15 seconds; needs `pyte` for the comparison of pictures).
- The game takes `curses` from `ui.py`, never by its own import: on Windows it is
  `wincurses.py`. Whatever new curses name the game uses must be in there too;
  `test_edition.py` fails when it isn't.
- Tests and scripts must not touch the player's records: set `HOME` (and unset or set
  `XDG_DATA_HOME`) in the same command. `asciiverse/player.py` does it itself.
- Build: `asciiverse/build-linux.sh` (docker), `asciiverse/build.sh` elsewhere; both leave
  the archive's contents in `out/`. `asciiverse/measure.py` measures it.
- Play it by script: `python3 asciiverse/play-check.py out/flipspire` (a minute). It reads
  the log's `table` and `state` lines (`Watch` in `session.py`); `FLIPPERS` in
  `player.py` are the two lower flippers, the same on every table. A new table goes into
  `TABLES` of `play-check.py` too.
- Release: `VERSION` in `session.py`, `asciiverse/news/<tag>.md`, tag `v<version>`, push,
  then run `asciiverse-smoke.yml` with that tag.
- Preview: `python3 asciiverse/record-preview.py out/flipspire`, then `thumbnail_at`.
