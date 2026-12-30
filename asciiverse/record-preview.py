#!/usr/bin/env python3
"""Records the catalog preview, asciiverse/flipspire.cast (hub/RECORDING.md): a
ball at 80x24, kept in play by a quick pair of flippers.

    python3 asciiverse/record-preview.py out/flipspire [out.cast]

Plays four games at a time until one of them is right: a pull of the plunger, a
long first ball, all four targets. Needs pyte and ptyprocess.
"""
import json
import os
import random
import sys
import tempfile
import threading
import time

from player import Game, flips

program = os.path.abspath(sys.argv[1])
if program.endswith(".py"):
    program = [sys.executable, program]
here = os.path.dirname(os.path.abspath(__file__))
target = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "flipspire.cast")
LONGEST = 45


def take(results):
    game = Game(program, tempfile.mkdtemp(), log="trace")
    game.wait("the table", lambda: game.logged("state"))
    time.sleep(1.2)
    game.launch(random.uniform(0.3, 0.9))
    bonus = None
    while time.time() < game.started + LONGEST:
        see = game.see()
        if see["used"] == 1 and not see["ball"] and "pulled" in see:
            break
        if bonus is None and game.shows("All four targets! +1000"):
            bonus = time.time() - game.started
        if side := flips(see):
            game.key(side)
            time.sleep(0.12)
        time.sleep(0.01)
    end = time.time() - game.started - 0.3
    score = int(game.see()["score"])
    print(f"         take: {end:.0f} s, {score} points, all four targets at {bonus or 0:.0f} s", flush=True)
    game.stop()
    results.append((bonus is not None and 15 < bonus and end - bonus > 4, score, bonus, end, game))


for _ in range(12):
    results = []
    takes = [threading.Thread(target=take, args=(results,)) for _ in range(4)]
    for one in takes:
        one.start()
        time.sleep(0.3)
    for one in takes:
        one.join()
    good = sorted((r for r in results if r[0]), key=lambda r: r[1])
    if good:
        break
else:
    sys.exit("none of the takes was right")
_, score, bonus, end, game = good[-1]

header = {"version": 3, "term": {"cols": 80, "rows": 24, "type": "xterm-256color"},
          "timestamp": int(time.time()), "idle_time_limit": 2.0,
          "command": "flipspire", "title": "Flipspire",
          "env": {"TERM": "xterm-256color", "COLORTERM": "truecolor", "LANG": "C.UTF-8"}}
with open(target, "w", encoding="utf-8") as file:
    file.write(json.dumps(header) + "\n")
    before = 0.0
    for at, text in list(game.output):
        if at <= end:
            file.write(json.dumps([round(at - before, 3), "o", text], ensure_ascii=False) + "\n")
            before = at
print(f"{target}: {end:.0f} s, {score} points, {os.path.getsize(target) / 1e6:.2f} MB")
