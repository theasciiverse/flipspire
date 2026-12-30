"""The table: ball, flippers, walls, bumpers and targets. No screen in here."""
import math,random

# English UI strings; the Translations app owns every language via ~/pi-translations.
DEFAULT_STRINGS = {'TITLE': 'FLIPSPIRE | SOLO PINBALL | 3 BALLS', 'HUD': 'SCORE {score} | balls used {used}/3', 'BEST': 'LOCAL BEST {best}', 'LAUNCH': 'Up launches ball {n} of 3', 'PULL': 'Up again lets go', 'SAVE': 'Ball saved! Up launches it again', 'BUMPER': 'Bumper +50 | hits {n}', 'TARGET': 'Top target +100', 'ALL': 'All four targets! +1000', 'FLIPPER': 'Flipper!', 'IN_PLAY': 'Ball in play. Left / Right flippers.', 'GAME_OVER': 'GAME OVER | Score {score}', 'OVER_TAIL': ' | R again | T tables', 'SAVED': 'Record saved locally.', 'NOT_SAVED': 'Record not saved (storage unavailable).', 'DRAIN': 'DRAIN', 'RESIZE': 'Resize to 70x24. Physics paused. Q quits.', 'PAUSED': 'PAUSED', 'CONTROLS': '↑ pull, ↑ let go | ← → flippers | Space pause | R restart | T tables | Q quit', 'NOTE': 'A tap lifts a flipper for 0.18 s, key repeat keeps it up.', 'WORD': '{word}! +1500', 'BRICK': 'Crunch!', 'BOOM': 'KABOOM!', 'WALL': 'The wall is down! +2000', 'HOUR': '{n} of 12 hours lit', 'MIDNIGHT': 'Midnight! All twelve strike! +3000', 'HORSE': 'Giddy-up! {n} of 4 horses', 'RIDE': 'A ride on every horse! +1000', 'RING': 'The brass ring! +200', 'LANDED': 'Perfect landing! +750', 'CRATER': 'Down in a crater. +150', 'WIND': 'wind', 'STRIKE': 'Lightning strike! +500', 'LIFT': 'Going up! +300', 'BELL': 'Ding!', 'DINNER': 'Dinner is served! The elevator is open. +800', 'MENU': 'PICK A TABLE', 'MENU_KEYS': '↑ ↓ choose | Enter play | Q quit',}
class Flipper:
 """A bat that really swings: the ball gets the speed of the spot it touches."""
 TURN=.31;SPEED=7.0;THICK=.5
 def __init__(self,x,y,sign,length=10):self.LENGTH=length;self.x=x;self.y=y;self.sign=sign;self.angle=self.TURN;self.spin=0
 def tip(self):return self.x+self.sign*self.LENGTH*math.cos(self.angle),self.y+self.LENGTH*math.sin(self.angle)
 def swing(self,up,dt):
  before=self.angle;change=self.SPEED*dt*(1 if up else .7)
  self.angle=max(-self.TURN,before-change) if up else min(self.TURN,before+change)
  self.spin=(self.angle-before)/dt if dt else 0
class Table:
 W=60;H=40;GRAVITY=30;TICK=1/480;FASTEST=72;BALL=.85;BUMPER=2.5
 BUMPERS=((27.5,11.5),(22,18),(33,18));TARGETS=(9,20,35,46);START=(56.5,36)
 # ax, ay, bx, by, bounce: outer walls, top, launch lane, the corner that turns the ball in, guide rails
 WALLS=((1,1,1,40,.6),(59,1,59,40,.6),(1,1,59,1,.6),(54,12,54,40,.6),(50,1,59,11,.55),(1,7,6,1,.55),(5,25,5,29,.5),(5,29,16,34,.35),(50,25,50,29,.5),(50,29,39,34,.35))
 GATE=(54,12,59,8);FLIPPERS=((16,34,1,10),(39,34,-1,10))
 ID='flipspire';NAME='Flipspire';BLURB='Where it all began: three bumpers and four targets.';INK=1;GOAL=None
 parts=()
 def __init__(self,S=None,seed=None):
  self.S=S or DEFAULT_STRINGS;self.random=random.Random(seed)
  self.scores=[0];self.used=[0];self.ball=False;self.over=False;self.x,self.y=self.START;self.vx=self.vy=0;self.bumper_cool=[0]*len(self.BUMPERS);self.target_cool=[0]*len(self.TARGETS);self.down=[False]*len(self.TARGETS);self.combo=0;self.message=self.S['LAUNCH'].format(n=1);self.balls=0;self.elapsed=0
  self.pull=None;self.lane=True;self.save=0;self.still=0;self.rest=0;self.holding=0;self.spot=(0,0);self.flippers=[Flipper(*f) for f in self.FLIPPERS];self.caught=None;self.pace=math.sqrt(self.GRAVITY/30);self.parts=self.build()
  self.walls=[(ax,ay,bx,by,b,min(ax,bx),max(ax,bx),min(ay,by),max(ay,by)) for ax,ay,bx,by,b in self.WALLS]
 def build(self):
  """The moving and special parts of this table."""
  return []
 def power(self):
  """How far the plunger is pulled, 0 to 1 and back, over and over."""
  if self.pull is None:return 0
  phase=self.pull/.9%2;return phase if phase<=1 else 2-phase
 def plunger(self):
  """First press pulls, second press lets go."""
  if self.ball or self.over:return False
  if self.pull is None:self.pull=0;self.message=self.S['PULL'];return False
  return self.launch(self.power())
 def launch(self,power=.5):
  if self.ball or self.over:return False
  if not self.again:self.used[0]+=1
  self.save=0 if self.again else 6;self.again=False
  self.ball=True;self.lane=True;self.caught=None;self.balls+=1;self.x,self.y=self.START;self.vx=0;self.vy=-(44+20*power)*self.pace*self.random.uniform(.99,1.01);self.combo=0;self.pull=None;self.still=0;self.message=self.S['IN_PLAY'];return True
 again=False
 def drain(self):
  self.ball=False;self.combo=0;self.x,self.y=self.START;self.vx=self.vy=0;self.lane=True
  if self.save>0:self.save=0;self.again=True;self.message=self.S['SAVE'];return
  if self.used[0]>=3:self.over=True;self.message=self.S['GAME_OVER'].format(score=self.scores[0]);return
  self.message=self.S['LAUNCH'].format(n=self.used[0]+1)
 def score(self,points):self.scores[0]+=points
 @staticmethod
 def nearest(x,y,ax,ay,bx,by):
  dx=bx-ax;dy=by-ay;t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)));return ax+t*dx,ay+t*dy
 def bounce(self,px,py,reach,bounce,vx=0,vy=0,kick=0):
  """Bounce off the point px,py, which itself moves with vx,vy. True when the ball ran into it."""
  dx=self.x-px;dy=self.y-py;far=math.hypot(dx,dy)
  if far>=reach or far==0:return False
  nx=dx/far;ny=dy/far;self.x=px+nx*reach;self.y=py+ny*reach;into=(self.vx-vx)*nx+(self.vy-vy)*ny
  if into>=0:return False
  # A slow ball rolls instead of trembling.
  push=-into*(1+(bounce if into<-3 else 0))+kick;self.vx+=push*nx;self.vy+=push*ny;return True
 def step(self,dt,left=False,right=False):
  dt=min(.06,max(0,dt));self.elapsed+=dt
  if self.pull is not None:self.pull+=dt
  self.bumper_cool=[max(0,v-dt) for v in self.bumper_cool];self.target_cool=[max(0,v-dt) for v in self.target_cool]
  steps=max(1,round(dt/self.TICK));tick=dt/steps
  for _ in range(steps):
   for flipper in self.flippers:flipper.swing(left if flipper.sign>0 else right,tick)
   for part in self.parts:part.step(self,tick)
   if self.ball:self.roll(tick,left or right)
 def roll(self,tick,held):
  if self.caught:self.caught.carry(self,tick);return
  if not self.lane:self.save=max(0,self.save-tick)
  self.vy+=self.GRAVITY*tick;speed=math.hypot(self.vx,self.vy)
  if speed>self.FASTEST:self.vx*=self.FASTEST/speed;self.vy*=self.FASTEST/speed
  self.x+=self.vx*tick;self.y+=self.vy*tick
  if self.lane:
   if self.x<52:self.lane=False
   if self.y>self.START[1]:self.y=self.START[1];self.vy=-52*self.pace # Too weak a push: the plunger tries again.
  else:self.bounce(*self.nearest(self.x,self.y,*self.GATE),self.BALL,.5)
  x,y,far=self.x,self.y,self.BALL+.5
  for ax,ay,bx,by,bounce,low,high,top,foot in self.walls:
   if low-far<x<high+far and top-far<y<foot+far:self.bounce(*self.nearest(self.x,self.y,ax,ay,bx,by),self.BALL,bounce)
  for i,(bx,by) in enumerate(self.BUMPERS):
   if abs(self.y-by)<4 and self.bounce(bx,by,self.BUMPER+self.BALL,.5,kick=17) and self.bumper_cool[i]==0:
    self.score(50);self.combo+=1;self.bumper_cool[i]=.15;self.message=self.S['BUMPER'].format(n=self.combo)
  for i,tx in enumerate(self.TARGETS):
   if self.y<5 and self.bounce(*self.nearest(self.x,self.y,tx-1.5,3,tx+1.5,3),self.BALL+.4,.6) and self.target_cool[i]==0:
    self.score(100);self.target_cool[i]=.7;self.down[i]=True;self.message=self.S['TARGET']
    if all(self.down):self.score(1000);self.down=[False]*len(self.down);self.target_cool=[1.5]*len(self.down);self.message=self.S['ALL']
  if not self.lane:
   for part in self.parts:
    part.meet(self,tick)
    if self.caught:return
  for flipper in self.flippers:
   if abs(self.y-flipper.y)>6 or abs(self.x-flipper.x)>flipper.LENGTH+3:continue
   px,py=self.nearest(self.x,self.y,flipper.x,flipper.y,*flipper.tip());turn=flipper.spin*flipper.sign
   if self.bounce(px,py,self.BALL+flipper.THICK,.25,-(py-flipper.y)*turn,(px-flipper.x)*turn) and flipper.spin<0:self.message=self.S['FLIPPER']
  # A ball that stays in one spot gets a nudge, unless a flipper holds it there on purpose.
  # Tapping can keep it in the crook of a flipper for ever, so that ends after eight seconds.
  self.holding=self.holding+tick if held else 0;self.rest+=tick
  if math.hypot(self.x-self.spot[0],self.y-self.spot[1])>3:self.spot=(self.x,self.y);self.still=self.rest=0
  elif self.holding>.5:self.still=0
  else:self.still+=tick
  if self.still>3 and not held or self.rest>8 and self.holding<2:self.still=self.rest=0;self.vx=(8 if self.x<27.5 else -8)*self.random.uniform(.8,1.5);self.vy=-16
  if self.y>41:self.drain()
