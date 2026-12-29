"""Independent host validation of exact WFF analytic slot math and transition clamp."""
from math import sin,radians,hypot,cos
def gap(a,b):return abs((a-b+900)%360-180)
def layout(h,m):
 s=(m-h+360)%360;n=0 if s<72 else 1 if s<144 else 2 if s<=216 else 3 if s<=288 else 4
 cells=[]
 for i in range(4):
  a=(h+(s*(i+.5)/max(n,1) if i<n else s+(360-s)*(i-n+.5)/max(4-n,1)))%360
  z=min(1,(min(68*sin(radians(min(gap(a,h),90)))-11,68*sin(radians(min(gap(a,m),90)))-7))/38)
  cells.append((a,z))
 j=min(range(4),key=lambda j:sum(gap(a,(i-j)*90)**2 for i,(a,z) in enumerate(cells)))
 return cells[j:]+cells[:j]
def point(a,r):return(r*sin(radians(a)),-r*cos(radians(a)))
def distance(a,b,r=68):return 2*r*sin(radians(gap(a,b)/2))
def rayclear(a,ray,r=68):return r*sin(radians(min(gap(a,ray),90)))
def lerpangle(a,b,q):return (a+((b-a+900)%360-180)*(1-q)+360)%360
min_rest=1;min_pair=100;min_lens=100;transitions=0;hidden=0
for t in range(1440):
 h=(t//60%12)*30;m=t%60*6
 oh=((t-1)//60%12)*30;om=(t-1)%60*6
 a=layout(h,m);prev=layout(oh,om)
 for i,(x,z) in enumerate(a):
  assert .75<z<=1
  min_rest=min(min_rest,z)
  assert rayclear(x,h)>38*z+10.9 and rayclear(x,m)>38*z+6.9
  for y,q in a[i+1:]:
   clr=distance(x,y)-38*(z+q);min_pair=min(min_pair,clr);assert clr>0
 for k in range(21):
  f=k/20;q=f*f*(3-2*f)
  ha=h-(1-q)*(30 if t%60==0 else 0);ma=m-(1-q)*6
  hp=point(ha,126);mp=point(ma,183);ld=hypot(hp[0]-mp[0],hp[1]-mp[1]);min_lens=min(min_lens,ld);assert ld>=57-1e-8
  angles=[lerpangle(a[i][0],prev[i][0],q) for i in range(4)]
  sizes=[]
  for i,x in enumerate(angles):
   z=a[i][1]+(prev[i][1]-a[i][1])*(1-q)
   terms=[z,(rayclear(x,ha)-11)/38,(rayclear(x,ma)-7)/38]+[(distance(x,y)/2-1)/38 for j,y in enumerate(angles) if j!=i]
   sizes.append(max(0,min(1,*terms)))
  for i,x in enumerate(angles):
   z=sizes[i]
   if z<.40:hidden+=1;continue
   assert rayclear(x,ha)+1e-6>=38*z+11
   assert rayclear(x,ma)+1e-6>=38*z+7
   for j in range(i+1,4):
    if sizes[j]>=.4:assert distance(x,angles[j])+1e-6>=38*(z+sizes[j])
  transitions+=1
print(f'PASS 1440 resting minute states; min scale {min_rest:.9f}, pair gap {min_pair:.3f}; {transitions} transition samples (hidden tiny transient gauges {hidden}); lens separation min {min_lens:.3f}')
