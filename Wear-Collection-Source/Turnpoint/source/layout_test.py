"""Independent continuous daily local plan reference model and exhaustive invariants."""
from math import ceil,isfinite,pi,hypot
def model(clock,start,duration,requested=None,ambient=False):
 if ambient:clock=int(clock//60)*60
 turn=duration/2 if requested is None else min(requested,duration/2)
 elapsed=(clock-start+86400)%86400
 inplan=elapsed<=duration+300
 e=elapsed if inplan else 0
 eta=start+2*min(turn,e)
 remaining=max(0,eta-start-e) if inplan else 0
 end=remaining/20
 offset=-((clock+remaining/2)%3600)/10
 goal=(duration-e-remaining/2)/10
 back=inplan and e>=turn
 home=inplan and e>=2*turn
 cue=back and not home and e<turn+60
 countdown=ceil(max(0,remaining if back else turn-e))
 return inplan,e,eta,remaining,end,offset,goal,back,home,cue,countdown
states=0
for start in [0, 60, 9*3600+29*60,23*3600+59*60]:
 for minutes in range(1,61):
  dur=minutes*60
  for req in [None,60,900,1800]:
   turn=dur/2 if req is None else min(req,dur/2)
   for elapsed in list(range(-60,dur+361,7))+[0,turn,turn+1,2*turn,dur,dur+300,dur+301]:
    for aod in [False,True]:
     clock=(start+elapsed)%86400
     inside,e,eta,r,end,off,goal,back,home,cue,countdown=model(clock,start,dur,req,aod)
     assert all(isfinite(v) for v in [eta,r,end,off,goal,countdown])
     assert 0<=end<=90 and 0<=countdown<=1800
     used_clock=int(clock//60)*60 if aod else clock
     # Compare on a circular 60-minute chapter; local midnight must not change angle.
     assert abs(((-end-off)*10-used_clock+1800)%3600-1800)<1e-7
     if inside:
      assert eta<=start+dur
      if not home:
       assert abs(((end-off)*10-eta+1800)%3600-1800)<1e-7
      assert abs(((goal-off)*10-(start+dur)+1800)%3600-1800)<1e-7
      assert back==(e>=turn) and home==(e>=2*turn)
      assert cue==(back and not home and e<turn+60)
     else:assert not back and not home and not cue and end==0
     states+=1
m=model(35340,34140,2760)
assert m[2]==36540 and m[-1]==180 and m[4]==60
assert model(35520,34140,2760)[9]
assert model(36900,34140,2760)[8]
print(f'PASS {states:,} local-clock/plan/turn/AOD states; circular chapter/ETA/deadline invariants, midnight and early-turn clamps.')
