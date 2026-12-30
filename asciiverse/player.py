"""Flipspire in a pseudo-terminal on any system, and a player for it, for
play-check.py, measure.py and record-preview.py. Needs pyte and ptyprocess (on
Windows pywinpty).

Every start has a home and a temporary folder of its own.
"""
import ctypes
import os
import re
import sys
import threading
import time

import pyte

WINDOWS = sys.platform == "win32"
# ncurses asks for the arrows' other codes, and a real terminal then sends those
ARROW = "\x1b[" if WINDOWS else "\x1bO"
KEYS = {"up": ARROW + "A", "down": ARROW + "B", "enter": "\r", "right": ARROW + "C", "left": ARROW + "D", "esc": "\x1b", "space": " ", "ctrl-c": "\x03"}
STRAY = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[<>=][0-9;:]*[a-zA-Z]|\x1b\[[0-9;]*t")
WHOLE = re.compile(r"\x1b\[[0-9;:<>=?$]*[a-zA-Z]|\x1b\][^\x07]*\x07|\x1b[^\[\]]")
# the hinge of every table's two lower flippers and which way they point (FLIPPERS in physics.py)
FLIPPERS = {"left": (16, 34, 1), "right": (39, 34, -1)}


class Stream(pyte.Stream):
    """pyte with two moves it doesn't know and ncurses makes: back a tab, and the last character again."""
    csi = {**pyte.Stream.csi, "Z": "back_tab", "b": "repeat"}
    events = pyte.Stream.events | {"back_tab", "repeat"}


class Screen(pyte.Screen):
    last = " "

    def draw(self, data):
        self.last = data[-1:] or self.last
        super().draw(data)

    def back_tab(self, count=1):
        for _ in range(count or 1):
            self.cursor.x = max((stop for stop in self.tabstops if stop < self.cursor.x), default=0)

    def repeat(self, count=1):
        self.draw(self.last * (count or 1))


class Game:
    def __init__(self, program, home, cols=80, rows=24, args=(), log="debug", env=(), before=""):
        self.home = home
        self.log = os.path.join(home, "flipspire.log")
        open(self.log, "w").close()
        self.temp = os.path.join(home, "temp")
        os.makedirs(self.temp, exist_ok=True)
        self.screen = Screen(cols, rows)
        self.stream = Stream(self.screen)
        self.lock, self.asking = threading.Lock(), threading.Lock()
        self.output = []  # (seconds since the start, text)
        environment = {k: v for k, v in os.environ.items()
                       if not k.startswith(("VTE_", "TERM_PROGRAM", "KITTY_", "WT_", "TMUX", "PI18N_", "XDG_"))
                       and k not in ("COLUMNS", "LINES", "ESCDELAY", "TERMINFO", "TERMINFO_DIRS")}
        environment.update(
            HOME=home, USERPROFILE=home, LOCALAPPDATA=os.path.join(home, "local"), PYTHONDONTWRITEBYTECODE="1",
            TMPDIR=self.temp, TEMP=self.temp, TMP=self.temp, LOG_LEVEL=log,
            TERM="xterm-256color", COLORTERM="truecolor", LANG="C.UTF-8", USER="player", LOGNAME="player")
        environment.update(env)
        command = [*([program] if isinstance(program, str) else program), *args]
        self.started = time.time()
        if WINDOWS:
            from winpty import PtyProcess
            # programs started by a CI runner are told to ignore Ctrl+C, and hand that on
            ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)
            self.pty = PtyProcess.spawn(["cmd.exe", "/c", *command, "2>" + self.log], dimensions=(rows, cols), env=environment)
        else:
            from ptyprocess import PtyProcessUnicode
            self.pty = PtyProcessUnicode.spawn(
                ["/bin/sh", "-c", 'log=$1; shift; ' + before + 'exec "$@" 2>"$log"', "sh", self.log, *command],
                dimensions=(rows, cols), env=environment)
        threading.Thread(target=self.read, daemon=True).start()
        threading.Thread(target=self.draw, daemon=True).start()

    def read(self):
        while True:
            try:
                text = self.pty.read(65536)
            except Exception:
                return
            for query, answer in (("\x1b[6n", "\x1b[1;1R"), ("\x1b[c", "\x1b[?62;22c")):
                if query in text:
                    self.pty.write(answer)
            self.output.append((time.time() - self.started, text))

    def draw(self):
        done, rest = 0, ""
        while True:
            new = len(self.output)
            if new == done:
                if not self.alive():
                    return
                time.sleep(0.005)
                continue
            text = rest + "".join(text for _, text in self.output[done:new])
            done = new
            cut = text.rfind("\x1b")
            rest = text[cut:] if cut >= 0 and len(text) - cut < 60 and not WHOLE.match(text[cut:]) else ""
            text = text[:len(text) - len(rest)] if rest else text
            with self.lock:
                self.stream.feed(STRAY.sub("", text))

    def alive(self):
        with self.asking:  # two threads ask, and ptyprocess can't take that
            return self.pty.isalive()

    def key(self, name):
        self.pty.write(KEYS.get(name, name))

    def lines(self):
        with self.lock:
            return list(self.screen.display)

    def shows(self, text):
        return any(text in line for line in self.lines())

    def picture(self):
        return "\n".join(line.rstrip() for line in self.lines())

    def resize(self, cols, rows):
        with self.lock:
            self.screen.resize(rows, cols)
        self.pty.setwinsize(rows, cols)

    def logged(self, what):
        """The log's lines that start with this word, without it."""
        with open(self.log, encoding="utf-8", errors="replace") as file:
            return re.findall(rf"^\d+ [A-Z]+ {what}\b(.*)$", file.read(), re.M)

    def see(self):
        """The newest state of the table, as numbers; none in the menu."""
        found = {}
        for what in ("table", "state"):
            for line in self.logged(what)[-1:]:
                found.setdefault("on", re.match(r" on=(\w+)|", line)[1])
                found.update((key, float(value)) for key, value in re.findall(r"(\w+)=(-?[\d.]+)(?= |$)", line))
        return found

    def wait(self, what, ready, seconds=30):
        end = time.time() + seconds
        while not ready():
            if time.time() > end or not self.alive():
                print(self.picture())
                with open(self.log, encoding="utf-8", errors="replace") as file:
                    print(file.read()[-3000:])
                self.stop()
                sys.exit(f"MISSING: {what}")
            time.sleep(0.03)
        print(f"{time.time() - self.started:5.1f} s  {what}", flush=True)

    def choose(self, number, name):
        """From the menu to a table."""
        self.wait("the menu", lambda: self.shows("PICK A TABLE") and self.shows("Enter play"), 10)
        self.key(str(number))
        self.wait(f"table {number} chosen", lambda: self.shows(f"► {number} {name}"), 5)
        time.sleep(0.2)
        before = len(self.logged("table"))
        self.key("enter")
        self.wait(name, lambda: len(self.logged("table")) > before and self.shows("FLIPSPIRE | " + ("THE FIRST TABLE" if name == "Flipspire" else name.upper()))
                  and self.shows("↑ pull"), 5)
        time.sleep(0.3)

    def launch(self, power=0.6):
        """Pulls the plunger and lets go near this power."""
        self.wait("a ball on the plunger", lambda: self.see().get("ball") == 0, 15)
        self.key("up")
        self.wait("the plunger pulled", lambda: self.see().get("pulled") == 1 and self.shows("Up again lets go"), 5)
        end = time.time() + 6
        while abs(self.see()["power"] - power) > 0.12 and time.time() < end:
            time.sleep(0.01)
        self.key("up")
        self.wait("the ball on its way", lambda: self.see()["ball"] == 1, 5)

    def ends(self, seconds=10):
        """Waits for the game's end; returns its exit code and how long that took."""
        start = time.time()
        while self.alive() and time.time() < start + seconds:
            time.sleep(0.01)
        if self.alive():
            self.stop()
            sys.exit("MISSING: it ends")
        taken = time.time() - start
        time.sleep(0.3)
        return self.pty.exitstatus, taken

    def stop(self):
        if self.alive():
            self.pty.terminate(force=True)


def flips(see):
    """The flipper a good player would lift now, or None."""
    if not see.get("ball") or see["vy"] < -3:
        return None
    for name, (x, y, way) in FLIPPERS.items():
        along = (see["x"] - x) * way
        if 2 < along < 11 and -4 < see["y"] - y - along * 0.3 < 0.6:
            return name
    return None
