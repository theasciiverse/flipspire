"""The part of curses this game uses, for Windows, where Python has no curses.

The windows-curses package has no build for Windows on ARM64, so this draws with
plain escape codes and reads the keys from the console itself (kernel32, through
ctypes). Only what changed since the last refresh() is written. Everything but
the class Console works on any system; test_wincurses.py plays through it on Linux.
"""
import re
import sys
import time

COLOR_BLACK, COLOR_RED, COLOR_GREEN, COLOR_YELLOW, COLOR_BLUE, COLOR_MAGENTA, COLOR_CYAN, COLOR_WHITE = range(8)
COLORS, COLOR_PAIRS = 256, 256
A_NORMAL = 0
A_STANDOUT, A_UNDERLINE, A_REVERSE, A_BLINK, A_DIM, A_BOLD = (1 << bit for bit in (16, 17, 18, 19, 20, 21))
SGR = ((A_BOLD, "1"), (A_DIM, "2"), (A_UNDERLINE, "4"), (A_BLINK, "5"), (A_REVERSE | A_STANDOUT, "7"))
KEY_DOWN, KEY_UP, KEY_LEFT, KEY_RIGHT, KEY_HOME, KEY_BACKSPACE = range(258, 264)
KEY_DC, KEY_IC, KEY_NPAGE, KEY_PPAGE, KEY_ENTER, KEY_END, KEY_RESIZE = 330, 331, 338, 339, 343, 360, 410
SEQUENCES = {"A": KEY_UP, "B": KEY_DOWN, "C": KEY_RIGHT, "D": KEY_LEFT, "H": KEY_HOME, "F": KEY_END,
             "2~": KEY_IC, "3~": KEY_DC, "5~": KEY_PPAGE, "6~": KEY_NPAGE}


def KEY_F(n):
    return 264 + n


class error(Exception):
    pass


pairs = {0: (-1, -1)}
screen = None


def has_colors():
    return True


def start_color():
    pass


def use_default_colors():
    pass


def init_pair(number, front, back):
    pairs[number] = (front, back)


def color_pair(number):
    return number << 8


def set_escdelay(milliseconds):
    pass


def curs_set(visible):
    screen.console.write("\x1b[?25h" if visible else "\x1b[?25l")


def style(attr):
    front, back = pairs.get(attr >> 8 & 0xFF, (-1, -1))
    codes = ["0"] + [code for bits, code in SGR if attr & bits]
    codes += [str(base + shade) if shade < 8 else f"{base + 8};5;{shade}" for base, shade in ((30, front), (40, back)) if shade >= 0]
    return f"\x1b[{';'.join(codes)}m"


class Window:
    """The whole screen. console has write(text), read(seconds) and size()."""

    def __init__(self, console):
        self.console = console
        self.wait = -1  # milliseconds; -1 waits for a key for ever
        self.shown = None
        self.y = self.x = 0
        self.erase()

    def keypad(self, on):
        pass

    def timeout(self, milliseconds):
        self.wait = milliseconds

    def nodelay(self, on):
        self.wait = 0 if on else -1

    def getmaxyx(self):
        return self.console.size()

    def erase(self):
        self.rows, self.cols = self.getmaxyx()
        self.cells = [[(" ", 0)] * self.cols for _ in range(self.rows)]

    def clear(self):
        self.shown = None
        self.erase()

    def move(self, y, x):
        if not (0 <= y < self.rows and 0 <= x < self.cols):
            raise error("move out of the window")
        self.y, self.x = y, x

    def addnstr(self, y, x, text, count, attr=0):
        self.move(y, x)
        row = self.cells[y]
        for char in str(text)[:max(0, count)]:
            if self.x >= self.cols:
                raise error("text runs out of the window")
            row[self.x] = (char if char.isprintable() else " ", attr)
            self.x += 1

    def addstr(self, *args):
        y, x, text, *attr = args if isinstance(args[0], int) else (self.y, self.x, *args)
        self.addnstr(y, x, text, len(str(text)), *attr)

    addch = addstr

    def refresh(self):
        out = []
        if self.shown is None or len(self.shown) != self.rows or len(self.shown[0]) != self.cols:
            out.append("\x1b[0m\x1b[2J")
            self.shown = [[(" ", 0)] * self.cols for _ in range(self.rows)]
        attr = None
        for y, (new, old) in enumerate(zip(self.cells, self.shown)):
            if new == old:
                continue
            at = -1
            # not the last cell of a row: the cursor would wait behind it
            for x in range(self.cols - 1):
                if new[x] == old[x]:
                    continue
                if at != x:
                    out.append(f"\x1b[{y + 1};{x + 1}H")
                char, look = new[x]
                if look != attr:
                    out.append(style(look))
                    attr = look
                out.append(char)
                at = x + 1
            self.shown[y] = new[:]
        if out:
            self.console.write("".join(out))

    def getch(self):
        key = self.console.read(None if self.wait < 0 else self.wait / 1000)
        if key is None:
            return -1
        if isinstance(key, int):
            return key
        if key == "\x1b":  # Esc, or the start of a key sent as an escape code
            rest = ""
            while len(rest) < 8 and (more := self.console.read(0)) is not None:
                if isinstance(more, int):
                    break
                rest += more
                if re.fullmatch(r"\[[0-9;]*[A-Za-z~]|O[A-Za-z]|[^\[O]", rest):
                    return SEQUENCES.get(rest[1:], -1)
        return ord(key)


class Console:
    """Windows' own console, 10 or newer."""

    KEYS = {0x25: KEY_LEFT, 0x26: KEY_UP, 0x27: KEY_RIGHT, 0x28: KEY_DOWN, 0x21: KEY_PPAGE, 0x22: KEY_NPAGE,
            0x23: KEY_END, 0x24: KEY_HOME, 0x2D: KEY_IC, 0x2E: KEY_DC, **{0x6F + n: KEY_F(n) for n in range(1, 13)}}

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        class KeyEvent(ctypes.Structure):
            _fields_ = [("down", wintypes.BOOL), ("repeat", wintypes.WORD), ("key", wintypes.WORD),
                        ("scan", wintypes.WORD), ("char", wintypes.WCHAR), ("control", wintypes.DWORD)]

        class InputRecord(ctypes.Structure):  # every other kind of event is as long or shorter
            _fields_ = [("kind", wintypes.WORD), ("event", KeyEvent)]

        self.byref, self.number, self.record = ctypes.byref, wintypes.DWORD(), InputRecord()
        self.kernel = kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetStdHandle.argtypes, kernel.GetStdHandle.restype = [wintypes.DWORD], wintypes.HANDLE
        kernel.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.GetNumberOfConsoleInputEvents.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.ReadConsoleInputW.argtypes = [wintypes.HANDLE, ctypes.POINTER(InputRecord), wintypes.DWORD,
                                             ctypes.POINTER(wintypes.DWORD)]
        self.input, self.output = kernel.GetStdHandle(-10 & 0xFFFFFFFF), kernel.GetStdHandle(-11 & 0xFFFFFFFF)
        self.modes = [(handle, self.mode(handle)) for handle in (self.input, self.output)]
        # no line editing, no echo, no mouse, no escape codes for keys; and Ctrl+C comes as
        # a key, for as a signal it would also hit the program that started the game
        kernel.SetConsoleMode(self.input, self.modes[0][1] & ~(0x1 | 0x2 | 0x4 | 0x10 | 0x200))
        # escape codes for the output, or there is no picture
        if not kernel.SetConsoleMode(self.output, self.modes[1][1] | 0x1 | 0x4):
            self.close()
            raise error("this console knows no escape codes; Windows 10 or newer is needed")

    def mode(self, handle):
        mode = self.number.__class__()
        if not self.kernel.GetConsoleMode(handle, self.byref(mode)):
            raise error("this is not a console")
        return mode.value

    def close(self):
        for handle, mode in self.modes:
            self.kernel.SetConsoleMode(handle, mode)

    def write(self, text):
        sys.stdout.write(text)
        sys.stdout.flush()

    def size(self):
        import os
        cols, rows = os.get_terminal_size(sys.stdout.fileno())
        return rows, cols

    def read(self, seconds):
        """A character, a KEY_ number, or None when no key came in time."""
        end = None if seconds is None else time.monotonic() + seconds
        while True:
            if not self.kernel.GetNumberOfConsoleInputEvents(self.input, self.byref(self.number)):
                raise EOFError("the console is gone")
            if self.number.value:
                if not self.kernel.ReadConsoleInputW(self.input, self.byref(self.record), 1, self.byref(self.number)):
                    raise EOFError("the console is gone")
                event = self.record.event
                if self.record.kind == 1 and event.down:
                    if event.key in self.KEYS:
                        return self.KEYS[event.key]
                    if event.char == "\x03":
                        raise KeyboardInterrupt
                    if event.char != "\0":
                        return event.char
                continue
            left = 0.004 if end is None else end - time.monotonic()
            if left <= 0:
                return None
            time.sleep(min(left, 0.004))


def wrapper(main, *args, console=None):
    global screen
    console = console or Console()
    try:
        console.write("\x1b[?1049h\x1b[0m\x1b[2J")
        screen = Window(console)
        return main(screen, *args)
    finally:
        try:
            console.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        finally:
            console.close()
