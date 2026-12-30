import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import flipspire
from bot import Bot
from tables import (TABLES, Brickyard, Carousel, ClockTower, MoonBase, PrintShop, Thunderstorm, TwoFloors)


def playing(kind, x, y, vx=0, vy=0, seed=1):
    t = kind(seed=seed)
    t.launch()
    t.lane = False
    t.x, t.y, t.vx, t.vy = x, y, vx, vy
    return t


class Tables(unittest.TestCase):
    def test_names_and_ids_differ(self):
        self.assertEqual(len({t.ID for t in TABLES}), len(TABLES))
        self.assertEqual(len({t.NAME for t in TABLES}), len(TABLES))

    def test_whole_games_end_and_score(self):
        for kind in TABLES:
            for seed in (1, 2):
                t = kind(seed=seed)
                bot = Bot(t)
                for _ in range(60 * 400):
                    bot.play()
                    self.assertTrue(math.isfinite(t.x + t.y) and 0 < t.x < 60 and 0 < t.y < 42, kind.NAME)
                    if t.over:
                        break
                self.assertTrue(t.over, kind.NAME)
                self.assertGreater(t.scores[0], 0, kind.NAME)

    def test_every_table_serves_every_pull(self):
        for kind in TABLES:
            for power in (0, .25, .5, .75, 1):
                t = kind(seed=3)
                t.launch(power)
                for _ in range(60 * 12):
                    t.step(1 / 60)
                    if not t.lane:
                        break
                self.assertFalse(t.lane, (kind.NAME, power))

    def test_word_is_spelled(self):
        t = playing(PrintShop, 7.5, 18, vy=-30)
        part = t.parts[0]
        part.lit = [False] + [True] * 5
        word = part.word
        t.step(.1)
        self.assertEqual(t.scores[0], 150 + 1500)
        self.assertNotEqual(part.word, word)
        self.assertEqual(part.lit, [False] * 6)

    def test_dynamite_takes_its_neighbors(self):
        t = playing(Brickyard, 30, 30)
        bricks = t.parts[0]
        bricks.bricks = {(c, r): 'brick' for c in range(7) for r in range(4)}
        bricks.bricks[3, 1] = 'dynamite'
        bricks.smash(t, (3, 1))
        self.assertEqual(len(bricks.bricks), 28 - 9)

    def test_wall_pays_once(self):
        t = playing(Brickyard, 30, 15)
        t.GRAVITY = 0
        t.parts[0].bricks = {}
        for _ in range(60 * 5):
            t.step(1 / 60)
        self.assertEqual(t.scores[0], 2000)
        t.y = 30
        t.step(1 / 60)
        self.assertEqual(len(t.parts[0].bricks), 28)

    def test_midnight(self):
        t = playing(ClockTower, 30, 30)
        clock = t.parts[0]
        clock.lit = [True] * 12
        clock.lit[6] = False
        t.x, t.y = clock.spot(6)
        t.step(1 / 60)
        self.assertEqual(t.scores[0], 100 + 3000)
        self.assertFalse(any(clock.lit))

    def test_horse_turns_the_ride(self):
        t = playing(Carousel, 27.5, 14.5)
        ride = t.parts[0]
        x, y = ride.spot(0)
        t.x, t.y, t.vx = x + 3.2, y, -20
        t.step(.05)
        self.assertLess(ride.speed, 0)
        self.assertEqual(t.scores[0], 75)

    def test_crater_catches_and_spits(self):
        t = playing(MoonBase, 10, 17)
        t.step(1 / 60)
        self.assertIs(t.caught, t.parts[0])
        self.assertEqual(t.scores[0], 750)
        t.step(.05)
        self.assertEqual((t.x, t.y), (10, 17))
        for _ in range(60):
            t.step(1 / 60)
        self.assertIsNone(t.caught)

    def test_charged_cloud_pays_more(self):
        t = playing(Thunderstorm, 13, 15.5, vy=-20)
        t.parts[0].charged = 0
        t.step(.1)
        self.assertEqual(t.scores[0], 500)

    def test_elevator_needs_the_bells(self):
        t = playing(TwoFloors, 3.4, 23)
        lift, bells = t.parts
        t.step(1 / 60)
        self.assertIs(t.caught, lift)
        for _ in range(90):
            t.step(1 / 60)
        self.assertIsNone(t.caught)
        self.assertLess(t.y, 25)
        for _ in range(120):
            lift.step(t, 1 / 60)
        t.x, t.y, t.vx, t.vy = 3.4, 23, 0, 0
        t.step(1 / 60)
        self.assertIsNone(t.caught)
        lift.open = True
        t.x, t.y = 3.4, 23
        t.step(1 / 60)
        self.assertIs(t.caught, lift)

    def test_new_ball_after_a_ride(self):
        t = playing(TwoFloors, 3.4, 23)
        t.step(1 / 60)
        t.ball = False
        t.launch()
        self.assertIsNone(t.caught)

    def test_each_table_keeps_its_own_best(self):
        with tempfile.TemporaryDirectory() as d, patch.object(flipspire, 'RECORDS', Path(d) / 'r.json'):
            flipspire.RECORDS.write_text(json.dumps({'best': 400, 'matches': 2}))
            t = PrintShop()
            t.scores[0] = 900
            self.assertTrue(flipspire.save_records(t))
            best = flipspire.best_scores(flipspire.load_records())
            self.assertEqual((best['flipspire'], best['printshop'], best['moonbase']), (400, 900, 0))


if __name__ == '__main__':
    unittest.main()
