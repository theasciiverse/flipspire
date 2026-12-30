import math
import os
import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import flipspire as a
class Tests(unittest.TestCase):
 def test_launch(self):
  g=a.Table(seed=1);self.assertTrue(g.launch());self.assertFalse(g.launch());self.assertEqual(g.used[0],1);self.assertLess(g.vy,0)
 def test_three_balls(self):
  g=a.Table()
  for _ in range(3):self.assertTrue(g.launch());g.save=0;g.drain()
  self.assertTrue(g.over);self.assertFalse(g.launch())
 def test_bumper(self):
  g=a.Table();g.launch();g.lane=False;g.x=22;g.y=21.4;g.vx=0;g.vy=-10;g.step(.02);self.assertEqual(g.scores[0],50);g.step(.01);self.assertEqual(g.scores[0],50)
 def test_left_flipper(self):
  g=a.Table();g.launch();g.lane=False;g.x=23;g.y=34;g.vy=5;g.vx=0;g.step(.05,True,False);self.assertLess(g.vy,0);self.assertGreater(g.vx,0)
 def test_right_flipper(self):
  g=a.Table();g.launch();g.lane=False;g.x=32;g.y=34;g.vy=5;g.vx=0;g.step(.05,False,True);self.assertLess(g.vy,0);self.assertLess(g.vx,0)
 def test_wall(self):
  g=a.Table();g.launch();g.lane=False;g.x=1.5;g.vx=-5;g.y=10;g.step(.01);self.assertGreater(g.vx,0)
 def test_target(self):
  g=a.Table();g.launch();g.lane=False;g.x=9;g.y=4.5;g.vx=0;g.vy=-20;g.step(.02);self.assertEqual(g.scores[0],100)
 def test_drain(self):
  g=a.Table();g.launch();g.save=0;g.lane=False;g.x=27.5;g.y=40.9;g.vy=20;g.step(.02);self.assertFalse(g.ball);self.assertFalse(g.over)
 def test_every_launch_differs(self):
  spots=set()
  for power in (0,.3,.6,1):
   g=a.Table(seed=3);g.launch(power)
   for _ in range(120):g.step(1/60)
   spots.add((round(g.x),round(g.y)))
  self.assertGreater(len(spots),2)
 def test_far_end_of_flipper_hits_harder(self):
  def rise(along):
   g=a.Table();g.launch();g.lane=False;f=g.flippers[0];g.x=f.x+along;g.y=f.y+along*math.tan(f.angle)-1.5;g.vx=g.vy=0;top=0
   for _ in range(30):g.step(1/240,True);top=min(top,g.vy)
   return -top
  self.assertGreater(rise(8),rise(4)+5)
 def test_four_targets(self):
  g=a.Table();g.launch();g.lane=False
  for x in g.TARGETS:g.x=x;g.y=4.6;g.vx=0;g.vy=-20;g.step(.02)
  self.assertEqual(g.scores[0],1400);self.assertEqual(g.down,[False]*4)
 def test_saved_once(self):
  g=a.Table();g.launch();g.drain();self.assertTrue(g.launch());self.assertEqual(g.used[0],1);g.drain();self.assertTrue(g.launch());self.assertEqual(g.used[0],2)
 def test_held_ball_stays(self):
  g=a.Table(seed=2);g.launch();g.lane=False;g.x=20;g.y=30;g.vx=g.vy=0
  for _ in range(600):g.step(1/60,True)
  self.assertTrue(g.ball);self.assertLess(abs(g.vx)+abs(g.vy),2)
 def test_records(self):
  with tempfile.TemporaryDirectory() as d,patch.object(a,'RECORDS',Path(d)/'r.json'):
   g=a.Table();g.scores[0]=123;self.assertTrue(a.save_records(g));self.assertEqual(a.load_records()['best'],123)
 def test_simulation_finite(self):
  import math
  g=a.Table();g.launch()
  for _ in range(5000):
   g.step(.03,True,True)
   if not g.ball:break
  self.assertTrue(all(math.isfinite(v) for v in (g.x,g.y,g.vx,g.vy)))
if __name__=='__main__':unittest.main()


class I18nTests(unittest.TestCase):
    def test_table_spanish(self):
        import flipspire
        S = dict(flipspire.DEFAULT_STRINGS)
        S["LAUNCH"] = "Arriba lanza la bola {n} de 3"
        tb = flipspire.Table(S)
        self.assertEqual(tb.message, "Arriba lanza la bola 1 de 3")
    def test_game_over_format(self):
        import flipspire
        tb = flipspire.Table()
        tb.used[0] = 3; tb.scores[0] = 99
        tb.drain()
        self.assertIn("99", tb.message)
