from panel import *

def daycents(cents,bp):
    return (cents*bp+BASIS//2)//BASIS

@lru_cache(maxsize=None)
def microfactor(cap,h):
    n,d=powers(cap,h)
    return divmod(n*10**14,d)

def gain(x,t,cap,pay):
    """Interval for dollar PV times 10^16. Half-up contract rounding."""
    assert screen(x,t,cap)
    issued=(x.s-t).days
    old=issued
    face=x.n
    start=None
    lo=hi=0
    for h,u in pay:
        if h<=0:
            old=h
            face-=u
            continue
        if start is None:
            start=face
            due=daycents(start,x.c)*(-old)
            lo=hi=-due*(10**14)
            old=0
        else:
            due=0
        cash=due+(daycents(face,x.c)-daycents(face,rates[t]))*(h-old)
        assert cash>=0
        df,rem=microfactor(cap,h)
        lo+=cash*df
        hi+=cash*(df+int(rem!=0))
        face-=u
        old=h
    assert face==0 and start is not None
    return lo,hi,start

def value(t,cap,plan,fee=0,disc=None):
    DOL=10**16
    bybank=defaultdict(int);dif=defaultdict(int);p=0
    for x in L:
        if not screen(x,t,cap):continue
        lo,hi,w=gain(x,t,cap if disc is None else disc,plan[x.no])
        p+=w
        bybank[x.bank]+=lo
        dif[x.bank]+=hi-lo
    gross=sum(bybank.values())
    low=sum(max(0,g-fee*DOL)for g in bybank.values())
    up=sum(max(0,g+dif[b]-fee*DOL)for b,g in bybank.items())
    nlow=sum(g>fee*DOL for g in bybank.values())
    nup=sum(g+dif[b]>fee*DOL for b,g in bybank.items())
    return low,up,p,nlow,nup,bybank,gross
