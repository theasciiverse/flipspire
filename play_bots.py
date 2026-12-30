"""Bots play whole games without a screen, to see whether the table is any good."""
import math,sys
from multiprocessing import Pool
from flipspire import Table
def game(job):
 skill,seed=job;t=Table(seed=seed);r=t.random;hold=[0,0];aim=0;n=0;mark=0;longest=0;bump=targ=flips=0
 while not t.over and n<60*600:
  n+=1
  if not t.ball:
   mark=n
   if t.pull is None:t.plunger();aim=r.random()*.9+.05
   elif abs(t.power()-aim)<.03:t.plunger()
  for i,f in enumerate(t.flippers):
   hold[i]=max(0,hold[i]-1);along=(t.x-f.x)*f.sign
   if not hold[i] and (skill=='mash' and r.random()<.05 or skill in('poor','good') and 2<along<11 and -4<t.y-f.y-along*.3<.6 and t.vy>-3 and r.random()<(.5 if skill=='good' else .12)):hold[i]=11;flips+=1
  b=t.bumper_cool[:];g=t.target_cool[:];t.step(1/60,hold[0]>0,hold[1]>0)
  bump+=sum(x>y for x,y in zip(t.bumper_cool,b));targ+=sum(x>y for x,y in zip(t.target_cool,g));longest=max(longest,n-mark)
  assert math.isfinite(t.x+t.y) and 0<t.x<60 and 0<t.y<42,(job,t.x,t.y)
 return skill,t.scores[0],n/60,longest/60,bump,targ,t.over
if __name__=='__main__':
 k=int(sys.argv[1]) if len(sys.argv)>1 else 40;S=('none','mash','poor','good')
 with Pool(6) as p:out=p.map(game,[(s,i) for i in range(k) for s in S],chunksize=2)
 for s in S:
  o=[x for x in out if x[0]==s];sc=sorted(x[1] for x in o);tm=sorted(x[2] for x in o);q=lambda a,f:a[int(f*(len(a)-1))]
  print(f"{s:5} score {q(sc,.1)} / {q(sc,.5)} / {q(sc,.9)}  zeros {sc.count(0)}  game {q(tm,.5):.0f}s  longest ball {max(x[3] for x in o):.0f}s  bumpers {sum(x[4] for x in o)/k:.0f}  targets {sum(x[5] for x in o)/k:.1f}  unfinished {sum(not x[6] for x in o)}")
