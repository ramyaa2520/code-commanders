import csv,random,datetime as dt,json
from pathlib import Path
root=Path(__file__).resolve().parent
random.seed(15)
out=root/'synthetic'
out.mkdir(exist_ok=True)
def save(name,header,rows):
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
res=[];metrics=[];bills=[];daily=[];labels=[]
for i in range(50):
    s=['EC2','RDS','EBS','S3'][sum(i>=x for x in [25,30,40])]
    rid=f'{s.lower()}-{i+1:03}'
    env='dev' if i<9 or 30<=i<33 else ['test','prod'][i%2]
    state=('unattached' if i<33 else 'attached') if s=='EBS' else ('active' if s=='S3' else 'running')
    size=[100,200,500][i%3] if i>=30 else None
    rate=([35,70,140][i%3] if i<25 else 180 if i<30 else size*.08 if i<40 else size*.023)
    kind=['t3.medium','t3.large','t3.xlarge'][i%3] if i<25 else {'RDS':'db.m5.large','EBS':'gp3','S3':'standard'}[s]
    res.append([rid,s,kind,env,state,size,round(rate,2),20 if state=='unattached' else 0])
    issue='idle' if i<5 else 'oversized' if i<9 else 'high_cpu' if i==9 else 'unused_storage' if state=='unattached' else ''
    if issue: labels.append([rid,issue])
for t in range(90):
    d=dt.date(2026,9,20)+dt.timedelta(days=t)
    total=0
    for i,(rid,s,kind,env,state,size,rate,days) in enumerate(res):
        u=random.uniform
        cpu=mem=None
        net=round(u(500,5000),2)
        if i<30:
            cpu,mem=(u(1,4),u(8,18)) if i<5 else (u(9,17),u(19,28)) if i<9 else (u(87,96),u(65,85)) if i==9 else (u(30,74),u(35,80))
            cpu,mem=round(cpu,2),round(mem,2)
            if i<5:net=round(u(0,8),2)
        if s=='EBS':net=None
        used=round(size*(.46+.003*t+u(0,.05)),2) if size else None
        metrics.append([d,rid,cpu,mem,net,used])
        spike=t in [25,52,83] and s=='S3'
        extra=0 if s=='EBS' or i<5 else round(net*.0005*(1+t/150)*(0.7 if d.weekday()>4 else 1)+(30 if spike else 0),2)
        base=round((used*.023 if s=='S3' else rate)/30,2)
        cost=round(base+extra,2)
        bills.append([d,rid,base,extra,cost]);total+=cost
    daily.append([str(d),round(total,2)])
save('resources','resource_id service resource_type environment state capacity_gb nominal_monthly_usd unattached_days',res)
save('resource_metrics','day resource_id cpu_pct memory_pct network_mb storage_used_gb',metrics)
save('billing_records','day resource_id base_usd usage_usd cost_usd',bills)
save('daily_costs','day cost_usd',daily)
save('expected_findings','resource_id issue',labels)
save('expected_spikes','day service',[ [daily[t][0],'S3'] for t in (25,52,83)])
summary=dict(mode='simulation',resources=len(res),last_30_days_usd=round(sum(x[1] for x in daily[-30:]),2),monthly_budget_usd=3000,daily_costs=daily,services={s:round(sum(b[-1] for b in bills[-1500:] if b[1].startswith(s.lower())),2) for s in ['EC2','RDS','EBS','S3']})
(out/'dashboard.json').write_text(json.dumps(summary,indent=2))
print(summary['last_30_days_usd'],summary['services'])
