"""Illustrative supplier business case. Not Bosch pricing, cost, bookings or forecast.
Run python model.py to regenerate results.json. All amounts RMB; annual cash proxy in RMB million.
"""
from pathlib import Path
import json
P=Path(__file__).parent
A=json.loads((P/'assumptions.json').read_text())
def calc(a):
    q=a['pool']*a['fit']*a['award']
    rows=[]
    for i,ramp in enumerate(A['common']['ramp']):
        units=q*ramp; price=a['asp']*(1-a['erosion'])**i; cost=a['cost']*(1-a['learning'])**i
        revenue=units*price/1e6; variable=units*cost/1e6
        margin=revenue-variable
        rows.append(dict(year=2028+i,units=units,price=price,cost=cost,revenue=revenue,variable=variable,contribution=margin,margin_rate=margin/revenue if revenue else None,cash_proxy=margin-A['common']['fixed']))
    npv=-A['common']['nre']+sum(r['cash_proxy']/(1+A['common']['discount'])**(i+1) for i,r in enumerate(rows))
    return dict(steady_units=q,rows=rows,npv=npv,undiscounted=-A['common']['nre']+sum(r['cash_proxy'] for r in rows))
def main():
    out={k:calc(a) for k,a in A['cases'].items()}
    b=A['cases']['base']; common=A['common']
    # PV of contribution per steady-state unit and fixed outlays. BE approximate unit vs award.
    pv_unit=sum(r*(b['asp']*(1-b['erosion'])**i-b['cost']*(1-b['learning'])**i)/(1+common['discount'])**(i+1) for i,r in enumerate(common['ramp']))
    pv_fixed=common['nre']+sum(common['fixed']/(1+common['discount'])**(i+1) for i in range(3))
    be_units=pv_fixed*1e6/pv_unit
    be_award=be_units/(b['pool']*b['fit'])
    discounts=[0,.05,.10,.15,.20]; awards=[.2,.3,.4,.5,.6]
    grid=[[calc(dict(b,award=s,asp=b['asp']*(1-d)))['npv'] for d in discounts] for s in awards]
    # Break-even starting ASP with erosion fixed; independent exact algebra.
    pv_revenue_per_price=out['base']['steady_units']*sum(r*(1-b['erosion'])**i/(1+common['discount'])**(i+1) for i,r in enumerate(common['ramp']))/1e6
    be_asp=b['asp']-out['base']['npv']/pv_revenue_per_price
    # Stress delay with fixed overhead maintained during delay; three selling years still modeled.
    delay=-common['nre']-common['fixed']/(1+common['discount'])+sum(r['cash_proxy']/(1+common['discount'])**(i+2) for i,r in enumerate(out['base']['rows']))
    out.update(be_units=be_units,be_award=be_award,be_asp=be_asp,be_discount=1-be_asp/b['asp'],sensitivity=dict(discounts=discounts,awards=awards,grid=grid),delay_npv=delay)
    assert abs(calc(dict(b,award=be_award))['npv'])<1e-8
    assert abs(calc(dict(b,asp=be_asp))['npv'])<1e-8
    assert abs(grid[2][0]-out['base']['npv'])<1e-8
    assert out['downside']['npv']<0<out['base']['npv']<out['upside']['npv']
    (P/'results.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
