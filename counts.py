"""Two settlement dates suffice for the individual price bound for the screened advances."""
from accounts import *

def loan_ceiling(a,prices,budget,alpha,biz=True):
    """Upper bound on price minus alpha times pre-rounding gain for one advance.

    Prices are in units 1/(M*scale*C). Gains are in 1/(M*C) dollars.
    The early/late pair check is exhaustive, with upward division at the end.
    No floating point comparisons are used.
    """
    i=idx(a.s)
    stream=prices(a)
    h=[d-T for d in range(i+1,idx(a.f)+1) if biz is False or (biz is True and business(date_of(d))) or (biz=='january' and (a.s!=D('2024-01-12') or d>=T))]
    price=[a.n*C*stream[d+T-i-1] for d in h]
    spread=a.c-rates[EVENT]
    one=curve(T-i,a.c,spread,540,h[-1])
    gain=[a.n*one[max(0,d)] for d in h]
    cheap=[j for j,v in enumerate(gain) if v<=budget]
    dear=[j for j,v in enumerate(gain) if v>budget]
    assert cheap and min(gain)>=0 and max(cheap)<min(dear,default=len(h))
    # Two cheap dates are bounded by the better of the two single-date scores.
    best=max(price[j]-alpha*gain[j] for j in cheap)
    # For a split across j and k, let u be the share paid on k. The lower
    # cost is gain[j]+u*step. Its endpoints dominate both single-date floors.
    for k in dear:
        if price[k]-alpha*gain[k]<=best:continue
        d=h[k]
        num,den=powers(540,d)
        saving=100*spread*C*num//(365*den)
        loss=-(-100*a.c*C*(den-num)//(365*den))
        for j in cheap:
            if h[j]<=0:
                # h[j] is nonpositive. The accelerated-interest coefficient
                # is rounded upward, the per-day saving downward.
                step=a.n*(d*saving+h[j]*loss)
            else:
                step=a.n*(d-h[j])*saving
            step=max(step,gain[k]-gain[j])
            assert step>budget-gain[j]>=0
            increment=price[k]-price[j]-alpha*step
            if increment<=0:continue
            u=(budget-gain[j])*increment
            best=max(best,price[j]-alpha*gain[j]+(u+step-1)//step)
    return best

def sparse_count(q,biz=True):
    assert biz in (True,False,'january')
    assert q['kind']=='count' and q['cost']==10000 and q['cap']==540
    assert all(type(w)==int and w>=0 for w in q['alpha'].values())
    scale=q['scale']
    priced,prices=full_prices(q)
    den=2*M*scale*C
    score=priced*C
    banks=defaultdict(list)
    opening=defaultdict(int)
    for a in L:
        all_prices=prices(a)
        biggest=a.n*C*max(y for d,y in enumerate(all_prices,idx(a.s)+1) if biz is not True or business(date_of(d)))
        if screen(a,EVENT,540):
            banks[a.bank].append(a)
            opening[a.bank]+=biggest
        else:score-=2*biggest
    assert len(banks)==547 and set(map(int,q['alpha']))<=set(banks)
    summary=[]
    for b,xs in banks.items():
        cap=(q['cost']*200+sum(error2(a,EVENT) for a in xs))*(M*C//200)
        slopes={0,q['alpha'].get(str(b),0)} if len(xs)>1 else {0}
        low=min(w*cap+sum(loan_ceiling(a,prices,cap,w,biz) for a in xs) for w in slopes)
        high=opening[b]
        score+=min(den-2*high,-2*low)
        summary.append([b,2*high,2*low])
    return score,den,summary
