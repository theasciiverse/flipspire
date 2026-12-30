#!/usr/bin/env python3
"""Original offline solo pinball for SSH terminals."""
import json,math,os,random,time
from session import data_folder,main,watch
from ui import curses,put,run

try:
    import pi18n
except ImportError:
    pi18n = None

# English UI strings; the Translations app owns every language via ~/pi-translations.
DEFAULT_STRINGS = {'TITLE': 'FLIPSPIRE | SOLO PINBALL | 3 BALLS', 'HUD': 'SCORE {score} | balls used {used}/3', 'BEST': 'LOCAL BEST {best}', 'LAUNCH': 'Up launches ball {n} of 3', 'PULL': 'Up again lets go', 'SAVE': 'Ball saved! Up launches it again', 'BUMPER': 'Bumper +50 | hits {n}', 'TARGET': 'Top target +100', 'ALL': 'All four targets! +1000', 'FLIPPER': 'Flipper!', 'IN_PLAY': 'Ball in play. Left / Right flippers.', 'GAME_OVER': 'GAME OVER | Score {score}', 'OVER_TAIL': ' | R restart', 'SAVED': 'Record saved locally.', 'NOT_SAVED': 'Record not saved (storage unavailable).', 'DRAIN': 'DRAIN', 'RESIZE': 'Resize to 70x24. Physics paused. Q quits.', 'PAUSED': 'PAUSED', 'CONTROLS': '↑ pull, ↑ let go | ← → flippers | Space pause | R restart | Q quit', 'NOTE': 'A tap lifts a flipper for 0.18 s, key repeat keeps it up.'}
RECORDS=data_folder()/'records.json'
class Flipper:
 """A bat that really swings: the ball gets the speed of the spot it touches."""
 LENGTH=10;TURN=.31;SPEED=7.0;THICK=.5
 def __init__(self,x,y,sign):self.x=x;self.y=y;self.sign=sign;self.angle=self.TURN;self.spin=0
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
 GATE=(54,12,59,8)
 def __init__(self,S=None,seed=None):
  self.S=S or DEFAULT_STRINGS;self.random=random.Random(seed)
  self.scores=[0];self.used=[0];self.ball=False;self.over=False;self.x,self.y=self.START;self.vx=self.vy=0;self.bumper_cool=[0,0,0];self.target_cool=[0,0,0,0];self.down=[False]*4;self.combo=0;self.message=self.S['LAUNCH'].format(n=1);self.balls=0;self.elapsed=0
  self.pull=None;self.lane=True;self.save=0;self.still=0;self.holding=0;self.spot=(0,0);self.flippers=(Flipper(16,34,1),Flipper(39,34,-1))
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
  self.ball=True;self.lane=True;self.balls+=1;self.x,self.y=self.START;self.vx=0;self.vy=-(44+20*power)*self.random.uniform(.99,1.01);self.combo=0;self.pull=None;self.still=0;self.message=self.S['IN_PLAY'];return True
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
   for flipper,up in zip(self.flippers,(left,right)):flipper.swing(up,tick)
   if self.ball:self.roll(tick,left or right)
 def roll(self,tick,held):
  if not self.lane:self.save=max(0,self.save-tick)
  self.vy+=self.GRAVITY*tick;speed=math.hypot(self.vx,self.vy)
  if speed>self.FASTEST:self.vx*=self.FASTEST/speed;self.vy*=self.FASTEST/speed
  self.x+=self.vx*tick;self.y+=self.vy*tick
  if self.lane:
   if self.x<52:self.lane=False
   if self.y>self.START[1]:self.y=self.START[1];self.vy=-52 # Too weak a push: the plunger tries again.
  else:self.bounce(*self.nearest(self.x,self.y,*self.GATE),self.BALL,.5)
  for ax,ay,bx,by,bounce in self.WALLS:self.bounce(*self.nearest(self.x,self.y,ax,ay,bx,by),self.BALL,bounce)
  for i,(bx,by) in enumerate(self.BUMPERS):
   if self.bounce(bx,by,self.BUMPER+self.BALL,.5,kick=17) and self.bumper_cool[i]==0:
    self.score(50);self.combo+=1;self.bumper_cool[i]=.15;self.message=self.S['BUMPER'].format(n=self.combo)
  for i,tx in enumerate(self.TARGETS):
   if self.bounce(*self.nearest(self.x,self.y,tx-1.5,3,tx+1.5,3),self.BALL+.4,.6) and self.target_cool[i]==0:
    self.score(100);self.target_cool[i]=.7;self.down[i]=True;self.message=self.S['TARGET']
    if all(self.down):self.score(1000);self.down=[False]*4;self.target_cool=[1.5]*4;self.message=self.S['ALL']
  for flipper in self.flippers:
   px,py=self.nearest(self.x,self.y,flipper.x,flipper.y,*flipper.tip());turn=flipper.spin*flipper.sign
   if self.bounce(px,py,self.BALL+flipper.THICK,.25,-(py-flipper.y)*turn,(px-flipper.x)*turn) and flipper.spin<0:self.message=self.S['FLIPPER']
  # A ball that stays in one spot gets a nudge, unless a flipper holds it there on purpose.
  self.holding=self.holding+tick if held else 0
  if math.hypot(self.x-self.spot[0],self.y-self.spot[1])>3 or self.holding>.5:self.spot=(self.x,self.y);self.still=0
  else:self.still+=tick
  if self.still>3 and not held:self.still=0;self.vx=(8 if self.x<27.5 else -8)*self.random.uniform(.8,1.5);self.vy=-16
  if self.y>41:self.drain()

CACHE={}
def load_records():
 """The records, read from disk only the first time and after a save: the screen asks in every frame."""
 if CACHE.get('path')!=RECORDS:CACHE.update(path=RECORDS,data=read_records())
 return CACHE['data']
def read_records():
 try:
  if RECORDS.is_symlink():return {}
  data=json.loads(RECORDS.read_text(encoding='utf-8'));return data if isinstance(data,dict) else {}
 except (OSError,ValueError):return {}
def save_records(table):
 try:
  if RECORDS.is_symlink() or not RECORDS.is_absolute():return False
  RECORDS.parent.mkdir(parents=True,exist_ok=True,mode=0o700);old=read_records();data={'best':max(max(table.scores),int(old.get('best',0))),'matches':int(old.get('matches',0))+1}
  tmp=RECORDS.with_suffix('.tmp');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|getattr(os,'O_NOFOLLOW',0),0o600)
  with os.fdopen(fd,'w') as f:json.dump(data,f)
  tmp.replace(RECORDS);CACHE.clear();return True
 except (OSError,ValueError,TypeError):return False

def loop(s):
 S=pi18n.load('flipspire',DEFAULT_STRINGS) if pi18n else DEFAULT_STRINGS
 s.timeout(16);g=Table(S);last=time.monotonic();paused=False;left_until=right_until=0;recorded=False;trail=[];note=''
 if curses.has_colors():
  curses.start_color();curses.use_default_colors()
  for i,c in enumerate((curses.COLOR_CYAN,curses.COLOR_MAGENTA,curses.COLOR_YELLOW,curses.COLOR_WHITE,curses.COLOR_GREEN),1):curses.init_pair(i,c,-1)
 def color(i):return curses.color_pair(i) if curses.has_colors() else 0
 while True:
  h,w=s.getmaxyx();key=s.getch();now=time.monotonic();dt=now-last;last=now;s.erase()
  if key in (27,ord('q'),ord('Q')):return
  if key in (ord('r'),ord('R')):g=Table(S);paused=False;recorded=False;note='';trail=[]
  if key==ord(' '):paused=not paused;left_until=right_until=0
  if key==curses.KEY_UP and not paused and g.plunger():trail=[]
  if key==curses.KEY_LEFT:left_until=now+.18
  if key==curses.KEY_RIGHT:right_until=now+.18
  left=now<left_until;right=now<right_until
  if w<70 or h<24:put(s,2,2,S['RESIZE']);s.refresh();continue
  if not paused and not g.over:g.step(dt,left,right);trail=(trail+[(g.x,g.y)])[-6:]
  watch(g,paused,(h,w))
  if g.over and not recorded:note=S['SAVED'] if save_records(g) else S['NOT_SAVED'];recorded=True
  boardw=min(w-6,(h-8)*3);boardh=h-8;ox=(w-boardw)//2;oy=4
  def pos(x,y):return oy+round(y/40*(boardh-1)),ox+round(x/60*(boardw-1))
  def draw(x,y,text,attr=0):yy,xx=pos(x,y);put(s,yy,xx,text,attr)
  def line(ax,ay,bx,by,char,attr):
   steps=max(1,round(max(abs(bx-ax)/60*boardw,abs(by-ay)/40*boardh)))
   for n in range(steps+1):draw(ax+(bx-ax)*n/steps,ay+(by-ay)*n/steps,char,attr)
  put(s,0,2,S['TITLE'],color(1)|curses.A_BOLD)
  put(s,1,2,S['HUD'].format(score=g.scores[0],used=g.used[0]),color(3)|curses.A_BOLD)
  put(s,2,2,S['BEST'].format(best=load_records().get('best',0)),color(2))
  line(6,1,50,1,'═',color(1));line(1,7,6,1,'╱',color(1));line(50,1,59,11,'╲',color(1));line(1,7,1,39,'║',color(1));line(59,11,59,39,'║',color(1));line(54,12,54,39,'│',color(1))
  for i,x in enumerate(g.TARGETS):draw(x-1,3,'▼▼▼',color(4)|curses.A_BOLD if g.target_cool[i]>0 else color(5) if g.down[i] else color(3))
  for i,(x,y) in enumerate(g.BUMPERS):
   hit=g.bumper_cool[i]>0;ink=color(4)|curses.A_BOLD if hit else color(2)|curses.A_BOLD;yy,xx=pos(x,y);wide=max(3,round(g.BUMPER*2/60*boardw)-2);tall=max(1,round(g.BUMPER*2/40*boardh)-2)
   for n in range(-(tall//2)-1,tall//2+2):
    edge=abs(n)>tall//2;row=('╭' if n<0 else '╰')+'─'*wide+('╮' if n<0 else '╯') if edge else '('+('●' if n==0 else '').center(wide)+')'
    put(s,yy+n,xx-wide//2-1,row,ink)
  line(5,25,5,29,'│',color(1));line(50,25,50,29,'│',color(1));line(5,29,16,34,'╲',color(1));line(50,29,39,34,'╱',color(1))
  for f,up in zip(g.flippers,(left,right)):line(f.x,f.y,*f.tip(),'━',color(3)|curses.A_BOLD if up else color(4))
  for x,y in trail[:-1]:draw(x,y,'·',color(4)|curses.A_DIM)
  draw(g.x,g.y,'●',color(3)|curses.A_BOLD)
  draw(25,39,S['DRAIN'],color(2))
  if not g.ball:draw(56.5,38,'↑',color(5))
  if g.pull is not None:put(s,3,ox,'█'*round(g.power()*20)+'░'*(20-round(g.power()*20)),color(3))
  if paused:put(s,3,max(2,w//2-6),S['PAUSED'],color(3)|curses.A_BOLD)
  if g.over:put(s,h//2,max(2,w//2-15),g.message+S['OVER_TAIL'],color(3)|curses.A_BOLD)
  put(s,h-3,2,note or g.message,color(3))
  put(s,h-2,2,S['CONTROLS'])
  put(s,h-1,2,S['NOTE'],color(1));s.refresh()
if __name__=='__main__':raise SystemExit(main(lambda:run(loop)))
