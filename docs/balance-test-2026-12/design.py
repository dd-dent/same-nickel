from math import comb
import itertools
B={(m,p):[comb(m,k)*p**k*(1-p)**(m-k) for k in range(m+1)] for m in range(2,31,2) for p in(.5,.65,.7,.75)}
def run(looks,bs,p):
    d={0:1.0};hi=lo=en=0;pn=0
    for n,c in zip(looks,bs):
        m=n-pn;pn=n;q={}
        for w,x in d.items():
            for k,y in enumerate(B[m,p]): q[w+k]=q.get(w+k,0)+x*y
        d={}
        for w,x in q.items():
            if w>=c: hi+=x;en+=n*x
            elif n-w>=c: lo+=x;en+=n*x
            else: d[w]=x
    return hi,lo,en+pn*sum(d.values())
out=[]
for N in (26,28,30,32):
  for r in (1,2):
    for inner in itertools.combinations(range(8,N-3,2),r):
        L=inner+(N,)
        for bs in itertools.product(*[range(n//2+3,n+1) for n in L]):
            if any(b>=c for b,c in zip(bs,bs[1:])): continue
            h,l,_=run(L,bs,.5)
            if h+l<=.05:
                H,_,E=run(L,bs,.75)
                if H>=.80: out.append((round(E,1),round(H,3),round(h+l,4),L,bs))
out.sort()
for x in out[:12]: print(x)
out.sort(key=lambda x:-x[1])
for x in out[:6]: print(x)
