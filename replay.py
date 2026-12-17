"""Second implementation: direct cash postings, integer cents and one common denominator.
Intentionally independent of the dated-price and interval programs.
"""
from pathlib import Path
from collections import Counter
from datetime import date, timedelta
import csv, json
from fractions import Fraction

ROOT = Path(__file__).resolve().parent
ASOF = date(2024, 1, 16)
def offset(d):
    return (date.fromisoformat(d)-ASOF).days

def read(name):
    with (ROOT/'data'/(name+'.csv')).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))

def interest(balance, rate):
    quotient, remainder = divmod(balance*rate,3650000)
    return quotient + (remainder >= 1825000)

def replay(record):
    nominal = record['discount_bp']==0
    assert record['discount_bp'] in (0,540)
    split = dict(record['payments'])
    net = Counter()
    held = Counter()
    payments = Counter()
    changes = Counter()
    frc = Counter()
    sales = Counter()
    last = 0
    transfer = offset('2023-05-01')
    num, den = (1,1) if nominal else (20000,20003)
    face=0
    tested=0
    min_split=10**20
    for row in read('loans'):
        number = int(row['row'])
        institution = int(row['bank'])
        rate = int(row['bp'])
        s,f,m = map(offset,(row['start'],row['final'],row['maturity']))
        remaining = int(row['cents'])
        open_days = dict(split.pop(number,[]))
        open_days[f]=remaining-sum(open_days.values())
        assert min(open_days.values())>=1
        if len(open_days)>1:
            min_split=min(min_split,min(open_days.values()))
        assert s<min(open_days) and max(open_days)==f<=m
        eligible = (s<0<f and rate>476 and
                    m*(rate-476)*20000**m > -s*rate*(20003**m-20000**m))
        if eligible:
            tested+=1
            net[institution]+=0
            last=max(last,f)
        balance=remaining
        old_interest=0
        new_interest=0
        changes[s]+=remaining
        special=institution==11 and s<transfer<f
        if special:frc[s]+=remaining
        # Accruals are posted day by day. Cash is settled before that day's accrual.
        for t in range(s,f+1):
            if t in open_days:
                paid=open_days[t]
                if eligible and t>0:
                    payments[institution,t]+=old_interest-new_interest
                changes[t]-=paid
                if special:frc[t]-=paid
                balance-=paid
                old_interest=new_interest=0
            if eligible and t==0:
                face+=balance
                net[institution]-=old_interest
            if balance:
                c=interest(balance,rate+100*(special and t>=transfer))
                old_interest+=c
                sales[t]+=c
                if eligible and t>=0:new_interest+=interest(balance,476)
        assert balance==0
    assert tested==679 and not split
    outstanding=transferred=income=0
    cumulative={}
    daily={}
    for t in range(offset('2023-03-09'),offset('2025-03-31')+1):
        outstanding+=changes[t]
        transferred+=frc[t]
        daily[t]=outstanding-(transferred if t>=transfer else 0)
        held[t]=outstanding
        cumulative[t]=income
        income+=sales[t]
    assert outstanding==0 and transferred==0
    for z in read('h41'):
        j=offset(z['wednesday'])
        assert abs(daily[j]-int(z['close_millions'])*10**8)<50000000
        assert abs(sum(daily[h]for h in range(j-6,j+1))-7*int(z['average_millions'])*10**8)<350000000
    for z in read('reports'):
        j=offset(z['asof'])
        assert abs(held[j]-int(z['balance_usd'])*100)<50000
        if record['receipts']:
            assert abs(cumulative[j]-int(z['accrual_usd'])*100)<50000
    scale=den**last
    cash={b:s*scale for b,s in net.items()}
    pv=[num**h*den**(last-h) for h in range(last+1)]
    for (b,h),v in payments.items():cash[b]+=v*pv[h]
    assert len(cash)==547
    return {b:Fraction(w,scale*100)for b,w in cash.items()},face,min_split

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without -O')
    for r in json.loads((ROOT/'certificates'/'paths.json').read_text(encoding='utf-8')):
        pv,face,floor=replay(r)
        print(r['id'],sum(v>r['hurdle'] for v in pv.values()),floor,face)
