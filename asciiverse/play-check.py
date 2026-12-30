"""Plays Flipspire on any system: the menu, the first table with its flippers,
pause, small and large windows and a whole game with its record, a ball on every
other table, and every way out, also a terminal that closes. Fails when something is not what it should be. For the
workflows, and for a look before a release; about a minute:

    python play-check.py PATH/TO/flipspire
    (pip install pyte ptyprocess; on Windows pyte pywinpty)
"""
import json
import os
import subprocess
import sys
import tempfile
import time

from player import WINDOWS, Game, flips

sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
program = os.path.abspath(sys.argv[1])
if program.endswith(".py"):
    program = [sys.executable, program]
command = program if isinstance(program, list) else [program]
FOLDER = {"win32": "local/flipspire", "darwin": "Library/Application Support/flipspire"}.get(sys.platform, ".local/share/flipspire")


def new_home():
    return tempfile.mkdtemp(prefix="flipspire-check-")


TABLES = ("Flipspire", "The Print Shop", "The Brickyard", "The Clock Tower", "The Carousel", "Moon Base", "Thunderstorm",
          "Upstairs, Downstairs")


def ready(game):
    game.wait("the menu", lambda: game.logged("menu") and game.shows("F L I P S P I R E") and game.shows("Q quit"))
    time.sleep(0.3)


print("--- options")
for option, words in (("--version", "Flipspire 1."), ("--help", "pull the plunger")):
    done = subprocess.run([*command, option], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0 and words in done.stdout, done
    print(done.stdout.strip().splitlines()[0])
assert subprocess.run([*command, "--nonsense"], capture_output=True, timeout=60).returncode == 2
assert subprocess.run([*command], stdin=subprocess.DEVNULL, capture_output=True, timeout=60).returncode == 1  # no terminal

print("--- the menu and the first table at 80x24")
home = new_home()
game = Game(program, home)
ready(game)
print(game.picture())
for number, name in enumerate(TABLES, 1):
    assert game.shows(f"{'►' if number == 1 else ' '} {number} {name}"), name
game.key("down")
game.wait("the second table chosen by arrow", lambda: game.shows("► 2 The Print Shop"), 5)
game.choose(1, TABLES[0])
picture = game.picture()
print(picture)
for part in ("LOCAL BEST 0", "Up launches ball 1 of 3", "═══", "║", "│", "╱", "╲", "▼▼▼", "╭", "╰", "●", "━━", "↑ pull", "← → flip", "Q quit", "DRAIN"):
    assert part in picture, f"{part} is not on the screen"
assert "?" not in picture and "\ufffd" not in picture and "â" not in picture

print("--- flippers, pause, windows")
rest = [line.count("━") for line in game.lines()]
for side in ("left", "right"):
    game.key(side)
    game.wait(f"the {side} flipper up", lambda: [line.count("━") for line in game.lines()] != rest, 5)
    game.wait("and down again", lambda: [line.count("━") for line in game.lines()] == rest, 5)
game.launch()
game.key("space")
game.wait("the pause", lambda: game.shows("PAUSED") and game.see()["paused"] == 1, 5)
time.sleep(0.4)
before = game.see()
time.sleep(0.8)
assert before == game.see(), (before, game.see())
game.resize(60, 20)
game.wait("a word about a small window", lambda: game.shows("Resize to 70x24"), 5)
for cols, rows in ((70, 24), (150, 45), (80, 24)):
    game.resize(cols, rows)
    game.wait(f"the table at {cols}x{rows}", lambda: game.shows("DRAIN") and game.shows("▼▼▼") and game.shows("Q quit")
              and f" size={cols}x{rows} " in game.logged("state")[-1], 5)
assert {k: before[k] for k in "xy"} == {k: game.see()[k] for k in "xy"}, "the ball moved during the pause"
game.key("space")
game.wait("the ball rolls on", lambda: game.see()["x"] != before["x"] or game.see()["y"] != before["y"], 5)

print("--- a ball on every other table")
for number, name in list(enumerate(TABLES, 1))[1:]:
    game.key("t")
    game.choose(number, name)
    game.launch((0.3, 0.6, 0.9)[number % 3])
    game.wait("the ball on the table", lambda: game.see()["x"] < 52 or game.see()["used"] and not game.see()["ball"], 12)
    print(game.picture())
game.key("t")
game.choose(1, TABLES[0])

print("--- a whole game")
game.key("r")
game.wait("a new game", lambda: game.see()["ball"] == 0 and game.see()["score"] == 0 and game.see()["used"] == 0, 5)
balls = flipped = 0
while not (now := game.see())["over"]:  # one look for both, or the game could end in between
    if not now["ball"]:
        assert balls < 6, "three balls, each saved at most once"
        game.launch((0.3, 0.6, 0.9)[balls % 3])
        balls += 1
    if flipped < 8 and (side := flips(game.see())):  # a good player's game takes minutes
        game.key(side)
        flipped += 1
        time.sleep(0.1)
    if time.time() > game.started + 300:
        game.stop()
        sys.exit("MISSING: the end of the game")
    time.sleep(0.03)
game.wait("the end of the game", lambda: game.shows("GAME OVER") and game.shows("Record saved locally."), 5)
score = int(game.see()["score"])
print(game.picture())
print(f"         {balls} launches, {flipped} flips, {score} points")
assert game.see()["used"] == 3 and score > 0 and score % 50 == 0
with open(os.path.join(home, FOLDER, "records.json"), encoding="utf-8") as file:
    assert json.load(file) == {"best": score, "matches": 1}
assert game.shows(f"LOCAL BEST {score}")


game.key("t")
game.wait("the score in the menu", lambda: any("1 Flipspire" in line and f" {score} " in line for line in game.lines()), 5)


def quits(game, key):
    game.key(key)
    code, taken = game.ends()
    print(f"         {key}: ended after {taken:.2f} s, code {code}")
    assert code == 0 and taken < (3 if WINDOWS else 0.8), (code, taken)  # ncurses' own wait after Esc is a second
    assert game.logged("end") == [""], "the log has no end"
    left = sorted(name for name in os.listdir(game.home) if name not in ("temp", "flipspire.log", "local", ".local", "Library"))
    assert not left and not os.listdir(game.temp), (left, os.listdir(game.temp))
    if not WINDOWS:
        end = "".join(text for _, text in game.output)[-120:]
        assert "\x1b[?1049l" in end and "\x1b[?25h" in end, repr(end)  # the shell's screen and cursor are back


print("--- ways out")
quits(game, "esc")
game = Game(program, home)
ready(game)
game.choose(1, TABLES[0])
assert game.shows(f"LOCAL BEST {score}"), game.picture()
quits(game, "q")
game = Game(program, home, env={"LANG": "C"})
ready(game)
assert game.shows("═══") and game.shows("►"), "without a language set: " + game.picture()
quits(game, "ctrl-c")



def closes(what, ignore):
    """A terminal that closes must end the game, also one that is told to ignore the signal."""
    import fcntl
    import pty
    import select
    import signal
    import struct
    import termios
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    home = new_home()

    def before():
        os.setsid()
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)
        signal.signal(signal.SIGHUP, signal.SIG_IGN if ignore else signal.SIG_DFL)
    running = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=subprocess.DEVNULL, preexec_fn=before, env={
        "HOME": home, "TERM": "xterm-256color", "LANG": "C.UTF-8", "PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"})
    os.close(slave)
    end, seen = time.time() + 2, b""
    while time.time() < end:
        if select.select([master], [], [], 0.05)[0]:
            seen += os.read(master, 65536)
    assert running.poll() is None and b"F L I P S P I R E" in seen, seen
    start = time.time()
    os.close(master)
    try:
        code = running.wait(5)
    except subprocess.TimeoutExpired:
        running.kill()
        running.wait()
        sys.exit(f"MISSING: it ends when {what}")
    print(f"         ended {time.time() - start:.2f} s after {what}, code {code}")


if not WINDOWS:
    closes("its terminal closed", False)
    closes("its terminal closed, with the hangup signal ignored", True)
print("ok")
