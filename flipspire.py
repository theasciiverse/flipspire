#!/usr/bin/env python3
"""Original offline solo pinball for SSH terminals."""
import json,os,time
from physics import DEFAULT_STRINGS,Table
from screen import Pen,board,choose,color,paint,start_colors
from session import data_folder,main,watch
from tables import TABLES
from ui import curses,put,run

try:
    import pi18n
except ImportError:
    pi18n = None

RECORDS=data_folder()/'records.json'
def load_records():
 try:
  if RECORDS.is_symlink():return {}
  data=json.loads(RECORDS.read_text(encoding='utf-8'));return data if isinstance(data,dict) else {}
 except (OSError,ValueError):return {}
def save_records(table):
 try:
  if RECORDS.is_symlink() or not RECORDS.is_absolute():return False
  RECORDS.parent.mkdir(parents=True,exist_ok=True,mode=0o700);old=load_records();data=dict(old,matches=int(old.get('matches',0))+1);key='best' if table.ID=='flipspire' else 'best_'+table.ID;data[key]=max(table.scores[0],int(old.get(key,0)))
  tmp=RECORDS.with_suffix('.tmp');fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|getattr(os,'O_NOFOLLOW',0),0o600)
  with os.fdopen(fd,'w') as f:json.dump(data,f)
  tmp.replace(RECORDS);return True
 except (OSError,ValueError,TypeError):return False

def best_scores(records):
 """The original table keeps its place in the file, so old records stay good."""
 out={}
 for table in TABLES:
  try:out[table.ID]=int(records.get('best' if table.ID=='flipspire' else 'best_'+table.ID,0))
  except (TypeError,ValueError):out[table.ID]=0
 return out

def loop(s):
 S=pi18n.load('flipspire',DEFAULT_STRINGS) if pi18n else DEFAULT_STRINGS
 s.timeout(16);start_colors();at=0
 while True:
  at=choose(s,TABLES,S,best_scores(load_records()),at)
  if at is None or not play(s,S,TABLES[at]):return

def play(s,S,kind):
 """One table until T, back to the menu (True), or Q (False)."""
 g=kind(S);last=time.monotonic();paused=False;left_until=right_until=0;recorded=False;trail=[];note='';best=best_scores(load_records())[kind.ID]
 while True:
  h,w=s.getmaxyx();key=s.getch();now=time.monotonic();dt=now-last;last=now;s.erase()
  if key in (27,ord('q'),ord('Q')):return False
  if key in (ord('t'),ord('T')):return True
  if key in (ord('r'),ord('R')):g=kind(S);paused=False;recorded=False;note='';trail=[]
  if key==ord(' '):paused=not paused;left_until=right_until=0
  if key==curses.KEY_UP and not paused and g.plunger():trail=[]
  if key==curses.KEY_LEFT:left_until=now+.18
  if key==curses.KEY_RIGHT:right_until=now+.18
  left=now<left_until;right=now<right_until
  if w<70 or h<24:put(s,2,2,S['RESIZE']);s.refresh();continue
  if not paused and not g.over:g.step(dt,left,right);trail=(trail+[(g.x,g.y)])[-6:]
  watch(g,paused,(h,w))
  if g.over and not recorded:note=S['SAVED'] if save_records(g) else S['NOT_SAVED'];recorded=True;best=max(best,g.scores[0])
  pen=Pen(s,*board(h,w))
  put(s,0,2,'FLIPSPIRE | '+('THE FIRST TABLE' if kind.ID=='flipspire' else kind.NAME.upper()),color(kind.INK,True))
  put(s,1,2,S['HUD'].format(score=g.scores[0],used=g.used[0]),color(3,True))
  put(s,2,2,S['BEST'].format(best=best),color(2))
  paint(g,pen,trail,left,right)
  if g.pull is not None:put(s,3,pen.ox,'█'*round(g.power()*20)+'░'*(20-round(g.power()*20)),color(3))
  if paused:put(s,3,max(2,w//2-6),S['PAUSED'],color(3,True))
  if g.over:put(s,h//2,max(2,w//2-15),g.message+S['OVER_TAIL'],color(3,True))
  put(s,h-3,2,note or g.message,color(3))
  put(s,h-2,2,S['CONTROLS'])
  put(s,h-1,2,S['NOTE'],color(1));s.refresh()
if __name__=='__main__':raise SystemExit(main(lambda:run(loop)))
