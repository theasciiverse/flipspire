# Flipspire

Pinball in the terminal: pull the plunger, keep the ball away from the drain, light
up all four targets. Three balls a game, and your best score stays on the screen.

**The game is by Greenisus1: https://github.com/Greenisus1/flipspire**

This is the Asciiverse edition, with new ball physics and a reworked table.
[PATCHES.md](PATCHES.md) lists everything it changes. The author's own README, with
the way to install his version on a Raspberry Pi, is
[README.upstream.md](README.upstream.md).

## Play

    av install flipspire
    av play flipspire

It runs on Linux, macOS and Windows and needs a UTF-8 terminal of **70x24 or larger**;
a larger window gets a larger table. The game is written in Python, but you need none:
an archive from this repository's releases has everything in it. Keep its files
together and start `flipspire`.

## Controls

| Key | |
|---|---|
| Up | pull the plunger; Up again lets go, the bar shows how hard |
| Left / Right | the flippers: a tap lifts one for 0.18 seconds, holding the key keeps it up |
| Space | pause |
| R | new game |
| Q or Esc | quit |

- A bumper is worth 50 points, a target at the top 100, all four targets 1000 more.
- A ball lost in its first seconds comes back, once.
- The nearer to its tip a flipper meets the ball, the harder it hits.

`flipspire --help` lists the keys, `flipspire --version` prints the version.

## Where things are kept

One small file, `records.json`, holds the best score and the number of games:

- Linux: `~/.local/share/flipspire`, or `$XDG_DATA_HOME/flipspire` if that is set
- macOS: `~/Library/Application Support/flipspire`
- Windows: `%LOCALAPPDATA%\flipspire`

The game makes no sound and opens no connections. If Greenisus1's Translations app has
left a language pack in `~/pi-translations`, the game reads it.

If something goes wrong, `LOG_LEVEL=debug flipspire 2>flipspire.log` keeps a log.

## Run or build from source

With Python 3.11 or newer, and nothing else:

    git clone https://github.com/theasciiverse/flipspire.git
    cd flipspire
    python3 flipspire.py

`python3 -m unittest test_flipperduet test_edition` runs the tests (with `pyte`
installed also the ones that compare pictures), `python3 play_bots.py` plays whole
games without a screen. `asciiverse/build-linux.sh` (with docker) and
`asciiverse/build.sh` (macOS, Windows) make the packaged game in `out/`.

## License

MIT, see [LICENSE](LICENSE). The packaged game contains parts of Python and, on Linux
and macOS, ncurses; their licenses are in `LICENSE-python.txt` and
`LICENSE-ncurses.txt`.
