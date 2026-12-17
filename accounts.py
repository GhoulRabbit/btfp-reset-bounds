"""Checks using every Wednesday and report date. No numerical solver or external library."""
from panel import *
from history import daycents
FIRST=D('2023-03-09')
TRANSFER=D('2023-05-01')
RECEIVER={41,815}
end=D('2025-03-31')
J=(end-FIRST).days+1
T=(EVENT-FIRST).days
R=(TRANSFER-FIRST).days
def date_of(j):return FIRST+timedelta(j)
def idx(s):return (s-FIRST).days
def gettab(key,sha):
    p=ROOT/'data'/(key+'.csv')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
    with p.open(encoding='utf-8',newline='') as f:
        r=csv.reader(f);next(r)
        yield from r
WEEKS=[(idx(D(d)),int(x),int(y))for d,x,y in gettab('h41','2333d3a25e9ea7851b603f36e2911be1423b2379071b053bb7852811df9c4d59')]
REPORTS=[(idx(D(d)),int(x),int(y))for d,x,pledge,y,url,sha in gettab('reports','b72b0ed1fef899639d22d377a2822dd8bbf04bf542acdffc3780c85de160d906')]
assert [j for j,w,y in WEEKS]==list(range(6,735,7))
assert len(REPORTS)==26 and REPORTS[-1]==(J-1,0,9043416000)
assert all((x,y)==H[date_of(j)]for j,x,y in WEEKS if date_of(j) in H)
assert {a.no for a in L if a.bank==11 and a.f>TRANSFER}==RECEIVER
assert all(business(a.s) and business(a.f) for a in L)
WKS=len(WEEKS);K0=2*WKS+len(REPORTS)
# Twice the maximum cumulative daily rounding error in cents.
DAYS=[sum(max(0,min(j,idx(a.f))-idx(a.s))for a in L)for j,y,z in REPORTS]

def full_prices(q):
    assert type(q['receipts']) is bool
    u=q['weights'];m=q['scale']
    assert len(u)==K0+len(REPORTS)*int(q['receipts'])
    assert type(m)==int and m>0 and all(type(x)==int for x in u)
    wp=[0]*J;mp=[0]*J;ip=[0]*J
    val=0
    for k,(d,w,a)in enumerate(WEEKS):
        for n,y,p in ((1,w,u[k]),(7,a,u[k+WKS])):
            val+=n*(2*p*y-abs(p))*M
            for j in range(d-n+1,d+1):wp[j]+=p
    for k,(d,y,r)in enumerate(REPORTS):
        p=u[2*WKS+k]
        val+=2*(p*y-500*abs(p))*100
        mp[d]+=p
        if q['receipts']:
            a=u[K0+k]
            val+=(2*a*r*100-(100000+DAYS[k])*abs(a))*BASIS
            for j in range(d):ip[j]+=a
    # val/2 is a lower bound on priced observations in (cent * weight) units.
    def prefix(v):
        z=[0]
        for w in v:z.append(z[-1]+w)
        return z
    P=prefix([x+y for x,y in zip(wp,mp)])
    D0=prefix(ip)
    Q=prefix([mp[d]+100*ip[d]for d in range(J)])
    def path(a):
        v=idx(a.s);f=idx(a.f)
        # Return per-cent accumulated price for a payment on day j.
        c=P[v]+a.c*D0[v]
        if a.no in RECEIVER:
            assert v<R<f
            return [P[min(h,R)]+(Q[h]-Q[R]if h>R else 0)+a.c*D0[h]-c for h in range(v+1,f+1)]
        return [P[h]+a.c*D0[h]-c for h in range(v+1,f+1)]
    return val,path

def certify(q,biz=True,details=False):
    t=EVENT;kind=q['kind'];cap=q['cap'];fee=q['cost'];sc=q['scale']
    assert kind in ('value','count','maximum')
    assert type(cap)==type(fee)==int and min(cap,fee)>=0
    assert kind!='maximum' or fee==0
    alpha={int(b):w for b,w in q['alpha'].items()}
    assert all(type(v)==int and v>=0 and (kind=='count' or v<=sc)for v in alpha.values())
    if kind=='maximum':assert all(v==sc for v in alpha.values())
    total,prices=full_prices(q)
    den=2*M*sc*C
    score=total*C
    base=defaultdict(int);aux=defaultdict(int);err=defaultdict(int)
    isbiz=[business(date_of(j))for j in range(J)]
    for a in L:
        s=idx(a.s);f=idx(a.f)
        p=prices(a)
        if biz:
            dates=[h for h in range(s+1,f+1)if isbiz[h]]
        else:dates=range(s+1,f+1)
        hmax=max(p[h-s-1]for h in dates)
        z=-2*C*a.n*hmax
        if not screen(a,t,cap):
            score+=z;continue
        b=a.bank
        base[b]+=z;err[b]+=error2(a,t)
        w=alpha.get(b,0)
        if kind=='maximum':
            assert w==sc
            g=[(-100*h*(a.c-rates[t])*C)//365 for h in range(f-T+1)]
        else:g=curve(T-s,a.c,a.c-rates[t],cap,f-T)
        aux[b]+=2*a.n*min(g[max(0,h-T)]*w-C*p[h-s-1]for h in dates)
    assert set(alpha)<=set(base)
    pieces=[]
    for b in base:
        other=aux[b]-(200*fee+err[b])*alpha.get(b,0)*(den//(200*sc))
        score+=other if kind!='count' else min(den+base[b],other)
        pieces.append((b,-base[b],-other))
    if details:return score,den,pieces
    return (-score if kind=='maximum' else score),den

def ledger(q,require=True,accrual=False):
    """Expand omitted final payments and sum realized holdings and daily interest in cents."""
    z=dict(q['payments'])
    assert len(z)==len(q['payments'])
    tot=[0]*J;w=[0]*J;inc=[0]*J;ties=0;plan={}
    for a in L:
        pay=z.pop(a.no,[])
        pay=pay+[[(a.f-EVENT).days,a.n-sum(p for h,p in pay)]]
        assert all(type(y)==int for pair in pay for y in pair)
        d=idx(a.s);r=a.n
        for h,p in pay:
            e=T+h
            assert d<e<=idx(a.f) and 0<p<=r and business(date_of(e))
            while d<e:
                moved=(a.no in RECEIVER and d>=R)
                tot[d]+=r
                if not moved:w[d]+=r
                bp=a.c+100*moved
                inc[d]+=daycents(r,bp)
                ties+=int((r*bp)%BASIS==BASIS//2)
                d+=1
            r-=p
        assert d==idx(a.f) and r==0
        plan[a.no]=pay
    assert not z
    stats=[0]*4;bad=0;res=[]
    for j,x,y in WEEKS:
        a=w[j]-x*M;c=sum(w[j-6:j+1])-7*y*M
        stats[0]=max(stats[0],abs(a));stats[1]=max(stats[1],abs(c))
        res.append([date_of(j),'week',a,c])
    for j,x,y in REPORTS:
        a=tot[j]-x*100;c=sum(inc[:j])-y*100
        stats[2]=max(stats[2],abs(a));stats[3]=max(stats[3],abs(c))
        bad+=abs(c)>50000
        res.append([date_of(j),'report',a,c])
    if require:
        assert stats[0]<M//2 and stats[1]<7*M//2 and stats[2]<50000,stats
        if accrual:assert stats[3]<50000,stats
    return plan,stats,ties,bad,res
