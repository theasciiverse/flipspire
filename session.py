"""Options, folders and the session log (Asciiverse edition).

LOG_LEVEL=info writes launches, scores and lost balls to standard error,
LOG_LEVEL=debug also every key and the table four times a second,
LOG_LEVEL=trace the table in every frame:

    LOG_LEVEL=debug flipspire 2>flipspire.log

Without the variable, or when standard error is the terminal, nothing is written.
"""
import logging
import os
import sys
import time
from pathlib import Path

VERSION = "1.1.0-av.1"
HELP = """Flipspire, solo pinball in the terminal. Eight tables, three balls, best scores kept.

  flipspire            play (70x24 or larger)
  flipspire --help     this text
  flipspire --version  the version

In the menu Up and Down (or 1 to 8) choose a table and Enter plays it.

Keys on a table:
  Up             pull the plunger; Up again lets go, the bar shows how hard
  Left, Right    the flippers; a tap lifts one briefly, holding the key keeps it up
  Space          pause
  R              new game
  T              back to the tables
  Q or Esc       quit"""

log = logging.getLogger("flipspire")
log.addHandler(logging.NullHandler())
log.propagate = False
log.setLevel(logging.CRITICAL + 1)
TRACE = 5


def data_folder():
    """Where this system keeps a program's data. $XDG_DATA_HOME wins where it is set."""
    home = Path(os.path.expanduser("~"))
    chosen = os.environ.get("XDG_DATA_HOME", "")
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
    elif os.path.isabs(chosen):
        base = Path(chosen)
    elif sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    else:
        base = home / ".local" / "share"
    return base / "flipspire"


def start_log():
    level = {"trace": TRACE, "debug": logging.DEBUG, "info": logging.INFO, "warn": logging.WARNING,
             "warning": logging.WARNING, "error": logging.ERROR}.get(os.environ.get("LOG_LEVEL", "").strip().lower())
    if level is None or sys.stderr is None or sys.stderr.isatty():
        return
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(relativeCreated)d %(levelname)s %(message)s"))
    logging.addLevelName(TRACE, "TRACE")
    log.addHandler(handler)
    log.setLevel(level)
    log.info("start version=%s", VERSION)


class Watch:
    """Tells the log what happens on the table, once a frame."""

    def __init__(self):
        self.before = None
        self.next = 0.0

    def __call__(self, table, paused, size):
        if not log.isEnabledFor(logging.INFO):
            return
        now = {"on": table.ID, "ball": int(table.ball), "used": table.used[0], "score": table.scores[0], "over": int(table.over),
               "paused": int(paused)}
        if now != self.before:
            log.info("table %s", " ".join(f"{key}={value}" for key, value in now.items()))
            self.before = now
        if log.isEnabledFor(TRACE) or log.isEnabledFor(logging.DEBUG) and time.monotonic() >= self.next:
            self.next = time.monotonic() + 0.25
            log.debug("state size=%dx%d x=%.2f y=%.2f vx=%.2f vy=%.2f power=%.2f pulled=%d message=%s", size[1], size[0],
                      table.x, table.y, table.vx, table.vy, table.power(), table.pull is not None, table.message)


watch = Watch()


def main(play):
    options = sys.argv[1:]
    if "--version" in options:
        print("Flipspire", VERSION)
        return 0
    if "--help" in options or "-h" in options:
        print(HELP)
        return 0
    if options:
        print(f"flipspire: unknown option {options[0]}; --help lists what there is", file=sys.stderr)
        return 2
    start_log()
    status = play()
    log.info("end")
    return status
