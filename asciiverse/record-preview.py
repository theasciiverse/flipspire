#!/usr/bin/env python3
"""Records the catalog preview, asciiverse/flipspire.cast (hub/RECORDING.md): past
the tables in the menu, then a ball on three of them at 80x24, kept in play by a
quick pair of flippers.

    python3 asciiverse/record-preview.py out/flipspire [out.cast]

Plays twelve takes, four at a time, and keeps the one with the best scores; a lost
ball halves its table's score. About two and a half minutes. Needs pyte and ptyprocess.
"""
import json
import math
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
SHOW = ((3, "The Brickyard", 12), (4, "The Clock Tower", 11), (7, "Thunderstorm", 12))  # number, name, seconds of play


def take(results):
    game = Game(program, tempfile.mkdtemp(), log="trace")
    game.wait("the menu", lambda: game.shows("PICK A TABLE"))
    time.sleep(1.3)
    for _ in range(8):  # past all the tables and back to the first
        game.key("down")
        time.sleep(0.75)
    marks, scores = [], []
    for number, name, seconds in SHOW:
        if marks:
            game.key("t")
            time.sleep(0.5)
        game.choose(number, name)
        game.launch(random.uniform(0.3, 0.9))
        marks.append(round(time.time() - game.started, 1))
        until = time.time() + seconds
        lost = 0
        while time.time() < until:
            see = game.see()
            if not see["ball"]:
                lost += 1
                game.launch(random.uniform(0.3, 0.9))
            if side := flips(see):
                game.key(side)
                time.sleep(0.12)
            time.sleep(0.01)
        scores.append(int(game.see()["score"]) // (1 + lost))
    end = time.time() - game.started
    print(f"         take: {end:.0f} s, tables at {marks}, scores {scores}", flush=True)
    game.stop()
    results.append((math.prod(scores), scores, end, game))


results = []
for _ in range(3):
    takes = [threading.Thread(target=take, args=(results,)) for _ in range(4)]
    for one in takes:
        one.start()
        time.sleep(0.3)
    for one in takes:
        one.join()
_, scores, end, game = max(results, key=lambda result: result[0])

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
print(f"{target}: {end:.0f} s, scores {scores}, {os.path.getsize(target) / 1e6:.2f} MB")
