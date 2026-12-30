"""Bots play whole games without a screen, to see whether the tables are any good."""
import math
import sys
from multiprocessing import Pool

from bot import Bot
from tables import TABLES


def game(job):
    kind, skill, seed = job
    t = TABLES[kind](seed=seed)
    bot = Bot(t, skill)
    n = mark = longest = nudges = 0
    while not t.over and n < 60 * 400:
        n += 1
        if not t.ball:
            mark = n
        before = t.still
        bot.play()
        nudges += before > 2.9 and t.still == 0 and t.ball
        longest = max(longest, n - mark)
        assert math.isfinite(t.x + t.y) and 0 < t.x < 60 and 0 < t.y < 42, (job, t.x, t.y)
    return kind, skill, t.scores[0], n / 60, longest / 60, nudges, t.over


if __name__ == '__main__':
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    kinds = [int(n) for n in sys.argv[2:]] or range(len(TABLES))
    skills = ('none', 'mash', 'poor', 'good')
    with Pool(6) as p:
        out = p.map(game, [(t, s, i) for i in range(k) for t in kinds for s in skills], chunksize=1)
    for t in kinds:
        table = TABLES[t]
        print(table.NAME)
        for s in skills:
            o = [x for x in out if x[:2] == (t, s)]
            sc = sorted(x[2] for x in o)
            tm = sorted(x[3] for x in o)
            q = lambda a, f: a[int(f * (len(a) - 1))]
            print(f"  {s:5} score {q(sc, .1):6} {q(sc, .5):6} {q(sc, .9):6}  zeros {sc.count(0):2}  game {q(tm, .5):4.0f}s  longest ball {max(x[4] for x in o):4.0f}s  nudges {sum(x[5] for x in o) / k:.1f}  unfinished {sum(not x[6] for x in o)}")
