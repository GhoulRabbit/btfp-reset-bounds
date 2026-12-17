"""Rebuild all numerical exhibits. The supplied prices and allocations are inputs to proof checks."""
import sys
if not __debug__: raise RuntimeError('Assertions must be enabled. Omit -O.')
from counts import *
from history import value, gain
from replay import replay
from fractions import Fraction as F
from decimal import Decimal, localcontext
from math import ceil, floor

out=ROOT/'results'
out.mkdir(exist_ok=True)
def table(name,header,rows):
    with (out/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def get(n):
    return json.loads((ROOT/'certificates'/(n+'.json')).read_text(encoding='utf-8'))

def fmt(x,digits=2,comma=False):
    z=F(x)
    with localcontext() as ctx:
        ctx.prec=40
        return format(Decimal(z.numerator)/Decimal(z.denominator),(',' if comma else '')+'.'+str(digits)+'f')

def make_tex(name,rows):
    (out/(name+'.tex')).write_bytes((''.join(' & '.join(map(str,r))+r' \\'+'\n' for r in rows)).encode())
def selected(t0=EVENT,cap=540):
    return [x for x in L if screen(x,t0,cap)]
samp=selected()
assert len(samp)==679 and len(set(a.bank for a in samp))==547
assert all(a.f<=EVENT for a in L if a.no in RECEIVER)
stats=[]
for tag,ls in [('all',L),('new',[a for a in L if a.s==EVENT]),('open',[a for a in L if a.s<EVENT<a.f]),
               ('higher',[a for a in L if a.s<EVENT<a.f and a.c>476]),('screened',samp)]:
    stats.append([tag,len(ls),len(set(a.bank for a in ls)),sum(a.n for a in ls)])
assert stats==[['all',9812,1806,75959384168901],['new',523,475,7003145349702],
    ['open',1588,1002,9198634173511],['higher',856,643,2738794318941],['screened',679,547,2305113427341]]
table('sample','set advances institutions original_cents',stats)
table('eligibility','row bank age spread_bp maturity_offset final_offset screened',
      ([a.no,a.bank,(EVENT-a.s).days,a.c-476,(a.m-EVENT).days,(a.f-EVENT).days,int(screen(a,EVENT,540))]
      for a in L if a.s<EVENT<a.f))

# A separate bridge exercise. Unique rows on each side of the institution-date link.
new=defaultdict(list);endings=defaultdict(list)
for a in L:new[a.bank,a.s].append(a);endings[a.bank,a.f].append(a)
links=[]
for key,v in endings.items():
    if len(v)!=1 or len(new[key])!=1:continue
    a=v[0];b=new[key][0]
    if a.m<=a.f or a.n!=b.n or a.c<=b.c:continue
    h=(min(a.m,b.f)-a.f).days
    assert h>0
    links.append((a,b,h,b.f<=a.m))
assert (len(links),len({a.bank for a,b,h,n in links}),sum(n for a,b,h,n in links))==(2489,722,2235)
pairs=[]
for cap in [300,540,800]:
    failed=nested=0
    for a,b,h,inside in links:
        accrued=F(a.n*(a.f-a.s).days*a.c,100*BASIS)
        savings=F(a.n*h*(a.c-b.c),100*BASIS)
        grow=F(RATE+cap,RATE)**h
        carry=accrued*(grow-1)
        pv=(savings-carry)/grow
        if pv<0:
            failed+=1
            nested+=int(inside)
        pairs.append((a.no,b.no,h,int(inside),cap,fmt(accrued),fmt(savings),fmt(carry),fmt(pv),int(pv<0)))
        if a.no==2513 and cap==540:
            assert b.no==5752 and h==9 and inside
            print('Cadence',fmt(accrued),fmt(savings),fmt(carry),fmt(pv))
    assert (failed,nested)=={300:(34,32),540:(61,56),800:(85,76)}[cap]
table('bridges','old_row new_row days nested carry_bp accrued gross carry pv_net negative',pairs)

# Upper counts. For each saved dollar-day, its payment cannot precede the next day.
# Integer upward division bounds the sum even over weekends. Rounding is then added.
limits=[]
for disc in [540,0]:
    cap=defaultdict(int);errors=defaultdict(int)
    for a in samp:
        for h in range(1,1+(a.f-EVENT).days):
            n,d=powers(disc,h)
            cap[a.bank]+=a.n*(-(-100*(a.c-476)*n*C//(365*d)))
        errors[a.bank]+=error2(a,EVENT)
    bound={b:F(amt,M*C)+F(errors[b],200) for b,amt in cap.items()}
    limits.extend([[disc,b,fmt(x,8),int(x>10000)] for b,x in sorted(bound.items())])
    assert sum(x>10000 for x in bound.values())=={540:251,0:253}[disc]
table('upper','discount_bp bank bound_usd above_10000_exact',limits)

# File-only counterexample. Leave at most $10,000 on each screened row.
tails=defaultdict(F)
for a in samp:
    left=500000 if a.n>=1000000 else a.n
    tails[a.bank]+=F(left*(a.f-EVENT).days*(a.c-476),100*BASIS)+F(error2(a,EVENT),200)
assert max(tails.values())<300

# Support constraints, verified on the full business-day domain.
weights=get('bounds')
traces=[];duals=[];lower={}
for label,q in weights.items():
    assert q['cap']==540 and q['receipts']==label.startswith('R')
    if label in ('P23','R32'):
        z,d,pieces=sparse_count(q)
        v=F(z,d);lower[label]=v
        traces.extend([label,b,f,c,d]for b,f,c in pieces)
        assert ceil(v)==int(label[1:])
        if label=='R32':
            loss=F(sum(abs(y) for y in q['weights'][K0:])*BASIS*100,M*q['scale'])
            assert v-loss*30000>31
            # If Zions, State Street and Flagstar all missed, use their
            # constrained price caps and the unrestricted caps elsewhere.
            gap3=F(z+sum(max(f-d,c)-(c if b in (65,68,1587) else f)
                         for b,f,c in pieces),d)
            assert gap3>F(451862846,10**8) and gap3-8000*loss>F(433,100)
            print('R32 triple exclusion margin',fmt(gap3,12),'at 8000',fmt(gap3-8000*loss,12))
            print('per $1 and with $30,000 extra',fmt(loss,12),fmt(v-30000*loss,9))
        else:
            assert not any(q['weights'][2*WKS:]) and sum(y!=0 for y in q['weights'])==19
            for test in ['january',False]:
                a,b,_=sparse_count(q,test)
                assert ceil(F(a,b))==(23 if test else 22)
                duals.append([label,str(test),a,b,fmt(F(a,b),10)])
    else:
        assert q['kind']=='value' and q['cost']==int(label[2:])
        z,d=certify(q)
        lower[label]=F(z,d)
    duals.append([label,'business',z,d,fmt(F(z,d),10)])
    print(label,'floor',fmt(lower[label],10),flush=True)
table('lower','experiment calendar numerator denominator decimal',duals)
table('bank_prices','experiment bank unrestricted constrained denominator',traces)

# Project the set of possible beneficiaries onto four disclosed identifiers.
# Every selected bank is weighted. All unselected multipliers equal zero.
ROSTER=(241,65,68,1587)
rows_by_bank={241:{3380,3381,3513},65:{7740},68:{7349},1587:{7381}}
assert all({a.no for a in samp if a.bank==b}==rows_by_bank[b] for b in ROSTER)
def membership(s):
    return ''.join(str(int(b in s)) for b in ROSTER)
prices4=get('roster')
assert set(prices4)=={'P1111','R1100','R1010','R1001'}
floors={'P1111':43282,'R1100':49296,'R1010':12885,'R1001':12885}
pricelist=[]
for label,q in prices4.items():
    assert q['kind']=='value' and q['cost']==10000 and q['cap']==540
    assert q['receipts']==label.startswith('R')
    assert {int(b)for b,u in q['alpha'].items() if u}=={b for b,t in zip(ROSTER,label[1:]) if t=='1'}
    amount=F(sum(q['alpha'].values()),q['scale'])
    z,d=certify(q)
    gap=F(z,d)
    lowermax=10000+gap/amount
    assert floors[label]<lowermax<floors[label]+1
    loss=F(sum(abs(y) for y in q['weights'][K0:])*BASIS*100,M*q['scale'])
    assert gap-8000*loss>0
    if label=='R1100':assert gap-100000*loss>0
    pricelist.append([label,z,d,amount.numerator,amount.denominator,fmt(lowermax,8),fmt(loss,12),fmt(gap-8000*loss,8)])
    print(label,'maximum gain lower bound',fmt(lowermax,8),flush=True)
table('roster_prices','subset margin_numerator margin_denominator mass_numerator mass_denominator bound_usd cost_per_extra_dollar margin_at_8000',pricelist)

# Ancillary stock observation used only in the conditional calculation.
april=[a for a in samp if a.bank==241]
assert all(a.f==D('2024-04-29')for a in april)
assert business(D('2024-04-26')) and not any(business(D('2024-04-26')+timedelta(h)) for h in [1,2])
rate=min(F(curve(T-idx(a.s),a.c,a.c-476,540,104)[104],10**6*C) for a in april)
allowance=F(sum(error2(a,EVENT)for a in april),200)
assert rate>F(1399299,10**9) and allowance==F(1097,200)
assert 8*10**6*rate-allowance>11188

def march():
    # A transparent version of P1111 using the two closes and one weekly average.
    first=D('2024-03-20')
    second=D('2024-03-27')
    assert max(a.s for a in L)<first
    total=7*H[second][1]-H[first][0]-H[second][0]-F(9,2)
    assert total==F(1371795,2)
    rows=[];others=0
    unit={241:F(192131232,10**6),65:F(30701744,10**6),68:F(29012716,10**6),1587:F(29012716,10**6)}
    err=Counter()
    for a in L:
        # A dollar paid on March 21 contributes -1. Payment from March 27
        # onward gives 5. For an unscreened loan, maximize over all dates.
        def price(h):
            if a.no in RECEIVER or h<=idx(first):return 0
            return min(5,h-idx(first)-2)
        if a.no not in set().union(*rows_by_bank.values()):
            others+=a.n*max(0,price(idx(a.f)))
            continue
        g=curve(T-idx(a.s),a.c,a.c-476,540,idx(a.f)-T)
        ratio,h=min((F(g[t-T],price(t)*C),t) for t in range(idx(first)+1,idx(a.f)+1)
                    if business(date_of(t)) and price(t)>0)
        assert date_of(h)==second and unit[a.bank]<=ratio
        err[a.bank]+=F(error2(a,EVENT),200)
        rows.append([a.no,a.bank,date_of(h),fmt(ratio,10),fmt(unit[a.bank],6)])
    gap=total-F(others,M)
    assert gap==F(461908670305,10**8)
    floor=(gap-sum(err[b]/unit[b] for b in ROSTER))/sum(1/u for u in unit.values())
    assert floor>43282
    table('march','advance bank argmin price_ratio used',rows)
    print('March excess',fmt(gap,8),'gain bound',fmt(floor,8))

def transport(plan):
    from matching import windows,reassign,mobile
    worst={}
    count=0
    for w in windows(plan):
        if w[0] not in worst or w[-1]<worst[w[0]][-1]:worst[w[0]]=w
        count+=1
    check=min(worst.values(),key=lambda w:w[-1])
    assert count==51304 and check[-4:]==[121295602,120631186,659997,4419]
    table('matching','start_exclusive end_inclusive slots originally_required extra_required margin',
          [worst[k] for k in sorted(worst)])
    print('Transport windows',count,'smallest slack',check[-1],'gain ceiling',fmt(max(mobile(plan)[2].values()),6))
    for trio in [(65,68,1253),(65,1587,1253),(99,1686,409)]:
        r=reassign(plan,trio)
        pv,face,amount=replay(r)
        assert max(pv[b]for b in trio)<100 and amount>=500000
        print('Replayed triple',*trio,'largest gain',fmt(max(pv[b]for b in trio),4))

def test_paths():
    summary=[];ex=[];gains=[];resids=[];identity=[];cash={}
    intersection=None
    known=set()
    patterns=defaultdict(set)
    projections=[]
    visited=set()
    for r in get('paths'):
        name=r['id'];fee=r['hurdle'];disc=r['discount_bp']
        assert fee==(0 if name.endswith('V0') else 10000)
        assert r['receipts']==(not name.startswith('P'))
        assert disc==(0 if name=='R253' else 540)
        plan,stats,ties,miss,rs=ledger(r,True,r['receipts'])
        resids.extend([name,*row]for row in rs)
        pv,face,minimum=replay(r)
        assert minimum>=500000
        lo,hi,actual,n0,n1,bybank,total=value(EVENT,540,plan,fee,disc)
        assert actual==face
        # Second implementation uses one common denominator for final cashflows.
        interval=defaultdict(int)
        for a in samp:
            x,y,_=gain(a,EVENT,disc,plan[a.no])
            interval[a.bank]+=y-x
        win={b for b,g in pv.items() if g>fee}
        assert name not in visited
        visited.add(name)
        if disc==540 and fee==10000:
            mask=membership(win)
            ac=r['receipts']
            april26=sum(p for a in april for h,p in plan[a.no] if h==104)
            assert pv[241]>=F(april26,100)*rate-allowance
            if name=='R32':assert april26==24072437002
            if name=='A5':assert april26==1500000
            if len(name)==5 and name[0] in 'PR' and set(name[1:])<={'0','1'}:
                assert name[1:]==mask
            patterns['P'].add(mask)
            if ac:patterns['R'].add(mask)
            projections.append([name,'R' if ac else 'P',mask,*(fmt(pv[b],6)for b in ROSTER),april26])
            for label in prices4:
                if label[0]=='R' and not ac:continue
                assert max(pv[b]for b,c in zip(ROSTER,label[1:])if c=='1')>floors[label]
        for b,x in sorted(pv.items()):
            assert bybank[b]<=x*10**16<=bybank[b]+interval[b]
            gains.append([name,b,fmt(x,10),int(x>fee)])
        net=sum(max(g-fee,0) for g in pv.values())
        num=len(win)
        assert lo<=net*10**16<=hi and n0==num==n1
        cash[name]=net
        if name in ('P23','R32','R251','R253'):
            assert num==int(name[1:])
            s=sorted(pv.values(),reverse=True)
            ex.append([name,num,fmt(F(face,10**11),3),fmt(s[num-1],2,True),fmt(s[num],2,True)])
            if num in (251,253):
                assert win=={b for j,b,v,test in limits if j==disc and test}
        if name=='P23':transport(plan)
        if name=='R32':
            intersection=win.copy()
            known=win.copy()
            identity.append([name,0,num,num])
        if name.startswith('A'):
            omit=set(r['omit'])
            assert omit<=intersection and not (omit&win)
            for a in samp:
                if a.bank in omit:assert sum(m for h,m in plan[a.no] if h>0)==500000
            intersection&=win
            identity.append([name,len(omit),num,len(intersection)])
        if 'V' in name:assert net>=lower[name]
        summary.append([name,disc,fee,num,face,fmt(net,8),minimum,*stats,ties,miss])
        print(name,'count',num,'net',fmt(net,6),'smallest split payment',minimum,flush=True)
    assert patterns['P']=={format(k,'04b') for k in range(1,16)}
    assert patterns['R']=={format(k,'04b') for k in [7,*range(9,16)]}
    table('projection','id accounts code bank241_usd bank65_usd bank68_usd bank1587_usd april26_bank241_cents',projections)
    print('All 15 principal and 8 accrual patterns verified.')
    assert not intersection and len(known)==32 and sum(r[1] for r in identity)==32
    assert [v[-1]for v in identity]==[32,25,18,13,7,6,0]
    table('witnesses','id discount_bp hurdle count at_reset_cents net_pv_usd minimum_split_cents max_W_cents max_sum_cents max_report_cents max_income_cents original_daily_ties reports_outside_income_band',summary)
    table('reconciliation','id date kind balance_error_cents sum_or_accrual_error_cents',resids)
    table('benefits','id bank gross_pv_usd passes',gains)
    make_tex('cases',ex)
    make_tex('intersection',identity)
    rows=[]
    for name in ['PV0','RV0','PV10000','RV10000']:
        a=lower[name];m=cash[name]
        r=ceil(10000*(m-a)/a)
        rows.append(['Balances' if name[0]=='P' else 'With accruals',format(int(name[2:]),','),format(floor(a),','),format(ceil(m),','),fmt(F(r,100))+r'\%'])
        assert r<=115
    make_tex('values',rows)

def comparison():
    tests=get('sensitivity')
    assert len(tests)==20
    result=[];dat=[];fr=[];hurdles=defaultdict(dict)
    for q in tests:
        t=D(q['date']);cap=q['cap'];fee=q['cost'];kind=q['kind']
        v,d=certificate(q);w=max(F(0),F(v,d))
        sel=selected(t,cap);banks=set(x.bank for x in sel)
        result.append([t,cap,fee,kind,len(sel),len(banks),sum(a.n for a in sel),v,d,fmt(w,8)])
        if kind=='value' and not fee:
            if cap==540:
                dat.append([t.strftime('%Y-%m-%d'),sum(orig[t].values()),rates[t],len(sel),len(banks),format(floor(w),',')])
            if t==EVENT:
                fr.append([cap,len(sel),len(banks),fmt(F(sum(a.n for a in sel),10**11),3),format(floor(w),',')])
        elif fee:hurdles[fee][kind]=w
    assert {x[0]for x in dat}=={str(d)for d,h in Counter(a.s for a in L).most_common(5)}
    assert len(dat)==5 and len(fr)==6 and len(hurdles)==5
    make_tex('dates',sorted(dat))
    make_tex('funding',sorted(fr))
    fees=[]
    for k,x in sorted(hurdles.items()):
        fees.append([format(k,','),format(floor(x['value']),','),ceil(x['count'])])
    make_tex('hurdles',fees)
    table('sensitivity','event discount_ceiling_bp hurdle kind selected_rows selected_banks face_cents raw_numerator raw_denominator bound',result)

if __name__=='__main__':
    comparison()
    march()
    test_paths()
    print('All integer bounds and all independent cash reconciliations passed.')