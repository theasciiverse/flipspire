"""Tests of the Asciiverse edition: records on every system, translations, and
wincurses.py, the stand-in for curses on Windows, which on Linux and macOS is
played in a pseudo-terminal and compared with the real curses.

    python3 -m unittest test_edition        (pip install pyte for the comparison)
"""
import ast
import codecs
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import flipspire
import pi18n
import session
import wincurses

HERE = Path(__file__).resolve().parent
POSIX = sys.platform != "win32"
sys.path.append(str(HERE / "asciiverse"))
try:
    from player import Screen, Stream
except ImportError:
    Screen = None


class RecordTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "new" / "records.json"
        self.enterContext(patch.object(flipspire, "RECORDS", self.path))
        self.table = flipspire.Table()

    def test_without_nofollow(self):
        nofollow = os.__dict__.pop("O_NOFOLLOW", None)  # as on Windows
        try:
            self.table.scores[0] = 70
            self.assertTrue(flipspire.save_records(self.table))
        finally:
            if nofollow is not None:
                os.O_NOFOLLOW = nofollow
        self.assertEqual(flipspire.load_records(), {"best": 70, "matches": 1})

    def test_best_stays(self):
        for score, best in ((300, 300), (100, 300), (500, 500)):
            self.table.scores[0] = score
            self.assertTrue(flipspire.save_records(self.table))
            self.assertEqual(flipspire.load_records()["best"], best)
        self.assertEqual(flipspire.load_records()["matches"], 3)

    def test_broken_file(self):
        self.path.parent.mkdir()
        self.path.write_bytes(b"\xff\xfe{")
        self.assertEqual(flipspire.load_records(), {})
        self.assertTrue(flipspire.save_records(self.table))

    @unittest.skipUnless(POSIX, "links and file modes are for POSIX systems")
    def test_private_and_no_link(self):
        self.assertTrue(flipspire.save_records(self.table))
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.path.rename(self.path.with_name("other"))
        self.path.symlink_to(self.path.with_name("other"))
        self.assertFalse(flipspire.save_records(self.table))

    def test_folder(self):
        with patch.dict(os.environ, {"HOME": "/h", "XDG_DATA_HOME": "", "LOCALAPPDATA": "L"}):
            for system, folder in (("linux", "/h/.local/share/flipspire"), ("darwin", "/h/Library/Application Support/flipspire"),
                                   ("win32", "L/flipspire")):
                if POSIX or system == "win32":
                    with patch.object(sys, "platform", system):
                        self.assertEqual(session.data_folder().as_posix(), folder)
            if POSIX:
                os.environ["XDG_DATA_HOME"] = "/x"
                self.assertEqual(session.data_folder().as_posix(), "/x/flipspire")


class TranslationTests(unittest.TestCase):
    def load(self, language, pack):
        with tempfile.TemporaryDirectory() as folder, patch.object(pi18n, "DIR", folder):
            Path(folder, "language").write_bytes(language)
            Path(folder, "flipspire.json").write_bytes(pack)
            return pi18n.load("flipspire", flipspire.DEFAULT_STRINGS)

    def test_pack(self):
        pack = {"lang": "fr", "strings": {"PAUSED": "ARRÊTÉ ↑", "HUD": "{points}", "LAUNCH": "bille {n", "DRAIN": 5, "NEW": "x"}}
        out = self.load(b"fr\n", json.dumps(pack, ensure_ascii=False).encode())
        self.assertEqual(out, {**flipspire.DEFAULT_STRINGS, "PAUSED": "ARRÊTÉ ↑"})

    def test_broken(self):
        for language, pack in ((b"\xff", b"{}"), (b"fr", b"\xff"), (b"fr", b"[1]"), (b"fr", b'{"lang":"fr","strings":[]}')):
            self.assertEqual(self.load(language, pack), flipspire.DEFAULT_STRINGS)


class WincursesTests(unittest.TestCase):
    def test_has_everything_the_game_uses(self):
        for path in HERE.glob("*.py"):
            name, text = path.name, path.read_text(encoding="utf-8")
            if name.startswith(("test_", "wincurses", "terminal", "ui")):
                continue
            self.assertNotRegex(text, r"(?m)^\s*(import|from) (.*, *)?curses\b", f"{name} must take curses from ui")
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "curses":
                    self.assertTrue(hasattr(wincurses, node.attr), f"{name} uses curses.{node.attr}")

    @unittest.skipUnless(POSIX, "there is only one curses on Windows")
    def test_same_numbers(self):
        import curses
        for name in dir(wincurses):
            if name.startswith(("KEY_", "COLOR_")) and name not in ("KEY_F", "COLOR_PAIRS"):
                self.assertEqual(getattr(wincurses, name), getattr(curses, name), name)

    def keys(self, *keys):
        class Console:
            waiting = list(keys)
            size = staticmethod(lambda: (24, 80))

            def read(self, seconds):
                return self.waiting.pop(0) if self.waiting else None
        window = wincurses.Window(Console())
        window.timeout(0)
        return [window.getch() for _ in range(len(keys) + 1)]

    def test_keys(self):
        self.assertEqual(self.keys("\x1b"), [27, -1])
        self.assertEqual(self.keys("q", wincurses.KEY_UP), [ord("q"), wincurses.KEY_UP, -1])
        self.assertEqual(self.keys(*"\x1b[D")[:2], [wincurses.KEY_LEFT, -1])
        self.assertEqual(self.keys(*"\x1bOCr")[:3], [wincurses.KEY_RIGHT, ord("r"), -1])


class ConsoleTests(unittest.TestCase):
    """wincurses.Console against a stand-in for Windows' kernel32: that it asks the right things."""

    def test_console(self):
        import ctypes
        events = [(16, 0, 0x26, "\0"), (1, 1, 0x26, "\0"), (1, 0, 0x26, "\0"), (1, 1, 0x10, "\0"), (1, 1, 0x51, "q"), (1, 1, 0x43, "\x03"), (1, 1, 0x1B, "\x1b")]
        modes = {1: 0x1F7, 2: 0x3}
        before = dict(modes)

        class Call:
            def __init__(self, do):
                self.do = do

            def __call__(self, *args):
                return self.do(*args)

        def get_mode(handle, mode):
            mode._obj.value = modes[handle]
            return 1

        def count(handle, number):
            number._obj.value = len(events)
            return 1

        def read(handle, record, wanted, number):
            kind, down, key, char = events.pop(0)
            record._obj.kind, record._obj.event.down, record._obj.event.key, record._obj.event.char = kind, down, key, char
            return 1

        class Kernel:
            GetStdHandle = Call(lambda which: {0xFFFFFFF6: 1, 0xFFFFFFF5: 2}[which])
            GetConsoleMode = Call(get_mode)
            SetConsoleMode = Call(lambda handle, mode: modes.update({handle: mode}) or 1)
            GetNumberOfConsoleInputEvents = Call(count)
            ReadConsoleInputW = Call(read)

        with patch.object(ctypes, "WinDLL", lambda *args, **named: Kernel, create=True):
            console = wincurses.Console()
            self.assertEqual(modes, {1: 0x1E0, 2: 0x7})
            window = wincurses.Window.__new__(wincurses.Window)
            window.console = console
            window.timeout(16)
            self.assertEqual([window.getch() for _ in range(2)], [wincurses.KEY_UP, ord("q")])
            self.assertRaises(KeyboardInterrupt, window.getch)
            self.assertEqual([window.getch(), window.getch()], [27, -1])
            console.close()
        self.assertEqual(modes, before)


CHILD = """
import os, select, sys
sys.path.insert(0, sys.argv.pop(1))
if os.environ["CURSES"] == "ours":
    import termios, tty, wincurses
    class Console:
        def __init__(self): self.old = termios.tcgetattr(0); tty.setraw(0)
        def close(self): termios.tcsetattr(0, termios.TCSADRAIN, self.old)
        def write(self, text): sys.stdout.write(text); sys.stdout.flush()
        def size(self): cols, rows = os.get_terminal_size(); return rows, cols
        def read(self, seconds): return os.read(0, 1).decode() if select.select([0], [], [], seconds)[0] else None
    wincurses.Console = Console
    sys.modules["curses"] = wincurses
import flipspire
sys.exit(flipspire.main(lambda: flipspire.run(flipspire.loop)))
"""


@unittest.skipUnless(POSIX and Screen, "needs a POSIX system and pyte")
class PictureTests(unittest.TestCase):
    """The game drawn by ncurses and by the stand-in must look the same."""

    def play(self, which, cols, rows, steps):
        import fcntl, pty, select, struct, termios
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        size = lambda c, r: struct.pack("HHHH", r, c, 0, 0)
        pid, fd = pty.fork()
        if pid == 0:
            fcntl.ioctl(0, termios.TIOCSWINSZ, size(cols, rows))
            os.execve(sys.executable, [sys.executable, "-c", CHILD, str(HERE)], {
                "HOME": home.name, "TERM": "xterm-256color", "LANG": "C.UTF-8", "CURSES": which, "PATH": os.defpath,
                "PYTHONDONTWRITEBYTECODE": "1"})
        screen = Screen(cols, rows)
        stream = Stream(screen)
        text = codecs.getincrementaldecoder("utf-8")()
        seen, whole = [], b""

        def look(seconds):
            nonlocal whole
            end = time.time() + seconds
            while time.time() < end:
                if select.select([fd], [], [], 0.05)[0]:
                    try:
                        data = os.read(fd, 65536)
                    except OSError:
                        return
                    whole += data
                    stream.feed(text.decode(data))
        look(1.5)
        for step in steps:
            if isinstance(step, tuple):
                fcntl.ioctl(fd, termios.TIOCSWINSZ, size(*step))
                screen.resize(step[1], step[0])
            else:
                os.write(fd, step)
            look(0.6)
            seen.append([[(c.data, c.fg, c.bold) if c.data != " " else " " for c in (screen.buffer[y][x] for x in range(screen.columns))]
                         for y in range(screen.lines)])
        end = time.time() + 5
        while not (done := os.waitpid(pid, os.WNOHANG))[0] and time.time() < end:
            look(0.1)
        if not done[0]:
            os.kill(pid, 9)
            os.waitpid(pid, 0)
        os.close(fd)
        self.assertEqual(done[1] if done[0] else "still running", 0)
        self.assertTrue(whole.rstrip().endswith((b"\x1b[?1049l", b"\x1b[?1049l\x1b[23;0;0t", b"\x1b[?1l\x1b>", b"\x1b[23;0;0t")), whole[-60:])
        return seen

    def test_same_picture(self):
        # the first table and a space, so that nothing moves; a small window; a big one; two
        # more tables on which nothing moves by itself, the second with 256 colors; and Esc
        steps = [b"\r ", (60, 20), (120, 40), (80, 24), b"t8\r ", b"t2\r ", b"\x1b"]
        both = {which: self.play(which, 80, 24, steps) for which in ("ncurses", "ours")}
        for n, (a, b) in enumerate(zip(both["ncurses"][:-1], both["ours"][:-1])):
            self.assertEqual(a, b, f"after step {n}")
        text = "\n".join("".join(c[0] for c in row) for row in both["ours"][3])
        for part in ("FLIPSPIRE | THE FIRST TABLE", "PAUSED", "║", "═", "▼▼▼", "╭", "●", "━"):
            self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
