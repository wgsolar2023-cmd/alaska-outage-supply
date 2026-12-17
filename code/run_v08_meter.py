# Measured water-plant load (ANTHC BMON meters) against the reserve.
# Independent of the dispatch model: stored energy = floor x battery capacity; the battery alone serves the measured 15-minute load.
import json, numpy as np, pandas as pd, csv
import os; V=os.environ.get('BMON_DIR','bmon'); OUTD=os.environ.get('MODEL_HOME',os.getcwd())   # BMON_DIR: folder with the meter files downloaded from anthc.bmon.org
Q=pd.read_csv(V+'/Output/priority_quarter_hours.csv',parse_dates=['AKST'])
# 1. independent check from the raw cumulative-energy files (kWh register), winter 2024/25
DL=pd.read_csv(V+'/Input/download.csv'); chk=[]
SITE={'Kwethluk_WTP':('Kwethluk','Water Treatment Plant Energy Use'),'Kotlik_WTP':('Kotlik','WTP Electrical Energy Usage'),'Buckland_WTP':('Buckland','WTP Electrical Energy Usage'),
      'Eek_WTP':('Eek','WTP Electrical Energy Usage'),'Eek_circulation':('Eek','Circulation Building Electrical Energy Usage')}
for st,(site,lab) in SITE.items():
    for per,w in (('2024',2024),('2025',2025)):
        r=DL[(DL.site==site)&(DL.label==lab)&(DL.period.astype(str)==per)]
        if not len(r): continue
        d=json.load(open(V+'/'+r.file.iloc[0]))['data']['readings']
        if len(d)<10: continue
        t=pd.to_datetime([x[0] for x in d])-pd.Timedelta(hours=9); e=np.array([x[1] for x in d],float)
        t0,t1=pd.Timestamp(f'{w}-12-01'),pd.Timestamp(f'{w+1}-03-01'); ts=(t-pd.Timestamp('1970-01-01')).total_seconds().values
        if t.min()>t0+pd.Timedelta(hours=6) or t.max()<t1-pd.Timedelta(hours=6): span=(t.max()-t.min()).total_seconds()/3600; raw=(e[-1]-e[0])/span; note='partial'
        else: e0,e1=np.interp([(t0-pd.Timestamp('1970-01-01')).total_seconds(),(t1-pd.Timestamp('1970-01-01')).total_seconds()],ts,e); raw=(e1-e0)/((t1-t0).total_seconds()/3600); note='full'
        q=Q[(Q.station==st)&(Q.winter==w)]; chk.append(dict(station=st,winter=w,raw_register_mean_kW=raw,package_mean_kW=q.mean_kW.mean(),monotone=bool((np.diff(e)>=-1e-6).all()),note=note))
CHK=pd.DataFrame(chk); print(CHK.round(3).to_string())
# 2. village generation from PCE for the same months and for the fiscal year
P=pd.read_csv(OUTD+'/data/l3_pce.csv',encoding='utf-8-sig',low_memory=False); P['comm']=P.community.str.upper()
num=lambda s:pd.to_numeric(s,errors='coerce').fillna(0)
P['gen']=num(P.diesel_kwh_generated)+num(P.hydro_kwh_generated)+num(P.wind_kwh_generated)+num(P.solar_kwh_generated)+num(P.other_kwh_generated)
def village(v,w):
    x=P[(P.comm==v.upper())]; fy=x[x.fiscal_year==w+1]                         # winter w (Dec w - Feb w+1) lies in fiscal year w+1
    djf=fy[fy.calendar_month.isin([12,1,2])]; days=90 if (w+1)%4 else 91
    return dict(fy_mean_kW=fy.gen.sum()/8760,djf_mean_kW=djf.gen.sum()/(days*24),djf_sales_kWh=num(djf.total_sales).sum(),djf_comfacil_kWh=num(djf.com_facil_sold_to).sum(),djf_govt_kWh=num(djf.govt_facil_sold_to).sum(),months=len(djf),
                peak_kW=num(fy.peak_consumption_kw).max())
# 3. statistics of the measured load and battery-alone duration from a reserve
ED=.949; rows=[]; prof={}
def series(st,w):
    q=Q[(Q.station==st)&(Q.winter==w)].set_index('AKST').mean_kW; return q
def duration(q,S,Hmax=72):
    """Hours the battery alone carries the measured load from each quarter-hour start with stored energy S (kWh); NaN where the record has a gap before the answer is known."""
    x=q.values; n=len(x); k=Hmax*4; out=np.full(n,np.nan)
    c=np.concatenate([[0],np.cumsum(np.nan_to_num(x)*.25/ED)]); bad=np.concatenate([[0],np.cumsum(np.isnan(x))])
    for i in range(n):
        j=np.searchsorted(c,c[i]+S,side='right')-1                              # last index with delivered-energy need <= S
        j=min(j,i+k,n)
        if bad[j]-bad[i]>0: continue
        if j==n and c[n]-c[i]<=S and n-i<k: continue                           # record ends before depletion or 72 h
        out[i]=(j-i)/4
    return out
def add(st,w,q,village_name):
    vi=village(village_name,w); m=vi['fy_mean_kW']; h=q.resample('h').mean(); hr=h.index.hour
    r=dict(station=st,winter=w,village=village_name,valid_quarters=int(q.notna().sum()),mean_kW=q.mean(),p99_kW=q.quantile(.99),max_kW=q.max(),min_kW=q.min(),cv_hourly=h.std()/h.mean(),
           night_over_day=h[(hr<6)].mean()/h[(hr>=8)&(hr<20)].mean(),share_of_djf_generation=100*q.mean()/vi['djf_mean_kW'] if vi['djf_mean_kW'] else np.nan,
           share_of_fy_mean=100*q.mean()/m,**vi)
    for o,hh in (('2h',2),('4h',4)):
        E=hh*m
        for f in (.5,.9):
            d=duration(q,f*E); ok=~np.isnan(d); r[f'n_{o}_{int(100*f)}']=int(ok.sum())
            r[f'med_h_{o}_{int(100*f)}']=np.nanmedian(d); r[f'min_h_{o}_{int(100*f)}']=np.nanmin(d)
            for T in (8,24,72): r[f'cov{T}_{o}_{int(100*f)}']=100*np.mean(d[ok]>=T)
    rows.append(r); prof[(st,w)]=(h.groupby(hr).mean()/h.mean()).values
VIL={'Kwethluk_WTP':'Kwethluk','Kotlik_WTP':'Kotlik','Buckland_WTP':'Buckland','Eek_WTP':'Eek','Eek_circulation':'Eek'}
for (st,w),g in Q.groupby(['station','winter']): add(st,w,series(st,w),VIL[st])
for w in (2024,2025):
    a,b=series('Eek_WTP',w),series('Eek_circulation',w); add('Eek_both_meters',w,(a+b),'Eek')
R=pd.DataFrame(rows); R.to_csv(OUTD+'/meter_water_plants.csv',index=False); CHK.to_csv(OUTD+'/meter_check.csv',index=False)
pd.DataFrame({f'{k[0]}_{k[1]}':v for k,v in prof.items()}).to_csv(OUTD+'/meter_profiles.csv',index_label='hour_AKST')
c1=['station','winter','mean_kW','max_kW','cv_hourly','night_over_day','fy_mean_kW','djf_mean_kW','share_of_djf_generation','peak_kW','djf_sales_kWh','djf_comfacil_kWh']
print(R[c1].round(2).to_string())
c2=['station','winter']+[c for c in R.columns if c.startswith(('med_h','min_h','cov8','cov24','cov72'))]
print(R[c2].round(1).T.to_string())
