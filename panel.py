"""Exact integer inputs, eligibility, and dated price certificates. No optimizer required."""
from pathlib import Path
import csv,json,hashlib
from datetime import date,timedelta
from collections import defaultdict,Counter
from typing import NamedTuple
from functools import lru_cache

ROOT=Path(__file__).resolve().parent
D=date.fromisoformat
EVENT=D('2024-01-16')
BASIS=3650000   # basis point days
M=100000000     # cents in a million dollars
RATE=3600000    # basis points per year over 360
W=10**9         # price and participation grid
C=10**10        # floor of dollar benefit per million dollars times C
FILES={'loans':'d27c8674a1d28bad92f4aead051153f37e9ef342b6892726d4e9f07d503d3716',
       'h41':'2333d3a25e9ea7851b603f36e2911be1423b2379071b053bb7852811df9c4d59'}
def rows(key):
    p=ROOT/'data'/(key+'.csv')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==FILES[key]
    with p.open(encoding='utf-8',newline='') as f:
        it=csv.reader(f)
        next(it)
        yield from it
class Loan(NamedTuple):
    no:int
    s:date
    m:date
    f:date
    bank:int
    n:int
    c:int
L=[Loan(int(i),D(s),D(m),D(f),int(b),int(n),int(c)) for i,s,m,f,b,n,c in rows('loans')]
byid={a.no:a for a in L}
H={D(d):(int(w),int(v))for d,w,v in rows('h41') if d>='2023-12-06'}
orig=defaultdict(Counter)
for x in L:orig[x.s][x.c]+=1
rates={d:next(iter(c)) for d,c in orig.items() if len(c)==1}
assert len(L)==len(byid)==9812 and len(orig)==251 and len(H)==67
assert len({x.bank for x in L})==1806
assert all(a.s<a.f<=a.m and a.n>0 for a in L)
assert sorted(str(s) for s in set(orig)-set(rates))==['2023-05-12','2023-06-29','2023-08-28','2024-01-17']
assert sum(a.n for a in L)==75959384168901
assert Counter(a.s for a in L).most_common(1)==[(EVENT,523)] and rates[EVENT]==476
HOLIDAYS=set(map(D,('2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-10-09 2023-11-23 '
'2023-12-25 2024-01-01 2024-01-15 2024-02-19 2024-05-27 2024-06-19 '
'2024-07-04 2024-09-02 2024-10-14 2024-11-11 2024-11-28 2024-12-25 2025-01-01 2025-01-20 2025-02-17').split()))
def business(d):return d.weekday()<5 and d not in HOLIDAYS
def margins(t):
    assert D('2023-12-04')<=t<=D('2024-03-11')
    for d,(w,v) in H.items():
        j=(d-t).days
        if j<=0:continue
        yield (j,1),w
        if j>=6:yield (j,7),v

@lru_cache(maxsize=None)
def powers(cap,h):
    return RATE**h,(RATE+cap)**h

def screen(x,t,cap):
    if not x.s<t<x.f or x.c<=rates[t]:return False
    a=(t-x.s).days*x.c
    m=(x.m-t).days
    n,d=powers(cap,m)
    return n*((x.c-rates[t])*m+a)>a*d

@lru_cache(maxsize=65536)
def curve(old,coupon,spread,cap,end):
    # Work in dollars per $1 million. Use integer division toward minus infinity.
    A=old*coupon
    return tuple(((h*spread+A)*n-A*d)*100*C//(365*d) for h in range(end+1) for n,d in [powers(cap,h)])

def error2(x,t):
    # Twice the outer rounding allowance in cents.
    return 2*(x.f-t).days+(t-x.s).days

def certificate(q):
    """Independently evaluate every permitted maturity. The solver is never trusted."""
    t=D(q['date']);cap=q['cap'];fee=q['cost'];kind=q['kind']
    assert isinstance(cap,int) and cap>=0 and isinstance(fee,int) and fee>=0
    assert kind in ('value','count')
    points=dict(margins(t));A=(max(H)-t).days+1
    dx=[0]*(A+1);total=0;seen=set()
    # Date prices are per $1m-day, including all seven days for weekly sums.
    for j,n,price in q['prices']:
        assert (j,n) in points and (j,n) not in seen and isinstance(price,int)
        seen.add((j,n))
        total+=price*n*(2*points[j,n]-(1 if price>0 else -1))
        dx[j-n+1]+=price;dx[j+1]-=price
    pref=[0];weight=0
    for a in dx[:-1]:
        weight+=a;pref.append(pref[-1]+weight)
    # Work in units 1/(2*M*W*C), or dollars per that denominator.
    den=2*M*W*C
    bound=total*M*C
    bank={int(k):v for k,v in q.get('alpha',{}).items()}
    assert all(isinstance(x,int) and x>=0 and (kind=='count' or x<=W) for x in bank.values())
    base=defaultdict(int);branch=defaultdict(int);err=defaultdict(int)
    for x in L:
        if x.f<=t:continue
        s=(x.s-t).days;f=(x.f-t).days
        start=max(0,s+1)
        m=pref[max(s,0)]
        z=(m-max(pref[start:f+1]))*2*x.n*C
        if not screen(x,t,cap):
            bound+=z
            continue
        b=x.bank
        base[b]+=z
        a=bank.get(b,0)
        g=curve(-s,x.c,x.c-rates[t],cap,f)
        assert len(g)==f+1 and min(g)>=0
        branch[b]+=2*x.n*min(a*g[h]-(pref[h]-m)*C for h in range(start,f+1))
        err[b]+=error2(x,t)
    assert set(bank)<=set(base)
    for b in base:
        # fee + error in dollars. Both terms are multiplied by alpha, which is in grid units.
        a=bank.get(b,0)
        q0=branch[b]-(200*fee+err[b])*a*(den//(200*W))
        bound+=q0 if kind=='value' else min(den+base[b],q0)
    assert den%(200*W)==0
    return bound,den
