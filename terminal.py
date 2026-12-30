"""What the game needs from the terminal on every system (Asciiverse edition):
which curses, where ncurses finds its terminals, a quick Esc, and an end when
the terminal is gone."""
import locale
import os
import select
import signal
import sys

from session import log

WINDOWS = sys.platform == "win32"
if WINDOWS:
    import wincurses as curses
else:
    import curses


def prepare():
    """Before curses starts."""
    signal.signal(signal.SIGTERM, stop)
    # Ctrl+C ends the game also where a script started it in the background and left that ignored
    signal.signal(signal.SIGINT, signal.default_int_handler)
    if WINDOWS:
        return
    # ncurses waits this long after Esc for the rest of an arrow key; its own default is a second
    os.environ.setdefault("ESCDELAY", "50")
    # the ncurses in the packaged game looks only where the system it was built on keeps its terminals
    folders = ["/etc/terminfo", "/lib/terminfo", "/usr/share/terminfo", "/usr/lib/terminfo"]
    if os.environ.get("TERMINFO_DIRS"):
        folders.insert(0, os.environ["TERMINFO_DIRS"])
    os.environ["TERMINFO_DIRS"] = ":".join(folders)
    # box lines need UTF-8, also where no language is set
    for name in ("", "C.UTF-8", "en_US.UTF-8", "UTF-8"):
        try:
            locale.setlocale(locale.LC_CTYPE, name)
        except locale.Error:
            continue
        if locale.nl_langinfo(locale.CODESET).upper().replace("-", "") == "UTF8":
            break


def gone():
    """Whether the terminal has closed. A Mac still calls a closed one a terminal,
    and tells of its end only when asked for input."""
    if WINDOWS:
        return False
    if not os.isatty(0):
        return True
    ask = select.poll()
    ask.register(0, select.POLLIN)
    return any(event & (select.POLLHUP | select.POLLERR | select.POLLNVAL) for _, event in ask.poll(0))


def stop(*_):
    raise SystemExit(143)


class Screen:
    """The curses window, which also notes the keys and notices when its terminal is gone."""

    def __init__(self, window):
        self.window = window

    def __getattr__(self, name):
        return getattr(self.window, name)

    def getch(self):
        key = self.window.getch()
        if key != -1:
            log.debug("key %s", key)
        elif gone():
            # without this a game that outlives its terminal would draw as fast as it can, for ever
            raise EOFError("the terminal is gone")
        return key
