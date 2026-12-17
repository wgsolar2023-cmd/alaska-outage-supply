"""Alaska PV-battery screening model of the companion study.
Usage: pip install numpy pandas scipy; cc -O3 -shared -fPIC -o dispatch.so dispatch.c; python run_model.py
Downloads (first run, into ./data): PVGIS 5.3 hourly series, AEDG monthly generation (get the CSV by hand from
https://akenergygateway.alaska.edu/explore/data/public_monthly_generation, CC-BY-4.0) and the PCE file l3_pce.csv from
ACEP's repository at a fixed commit. The PCE file carries no redistribution licence: do not republish it or input tables made from it.
Writes results.csv (one row per plant and case) and prints the medians."""
import csv,ctypes,os,statistics as st,subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd
from scipy.signal import lfilter
H=os.path.dirname(os.path.abspath(__file__)); DATA=os.environ.get('MODEL_DATA',H+'/data'); os.makedirs(DATA,exist_ok=True)
PCE='https://raw.githubusercontent.com/acep-uaf/ak-energy-statistics/4f2420b531/data/l3/consolidated/l3_pce.csv'
SC=pd.read_csv(H+'/communities.csv',index_col=0); EU=(lambda u:u[u.source!='imputed'])(pd.read_csv(H+'/units.csv',index_col=0)) if os.path.exists(H+'/units.csv') else pd.DataFrame(columns=['source','units_kw','smallest_kw']); C=list(SC.index)
def get(url,f):
    if not os.path.exists(f): subprocess.run(['curl','-sSfL','--retry','3','-o',f+'.part',url],check=True); os.replace(f+'.part',f)
    return f
def pv(c):
    f=get(f"https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat={SC.lat[c]}&lon={SC.lon[c]}&raddatabase=PVGIS-ERA5&startyear=2005&endyear=2023&pvcalculation=1&peakpower=1&loss=14&angle=45&aspect=0&outputformat=csv",f"{DATA}/pv_{c.replace(' ','_')}.csv")
    return np.array([float(l.split(',')[1]) for l in open(f) if l[:2]=='20'])/1000
T=pd.date_range('2005-01-01','2023-12-31 23:00',freq='h'); N=len(T); mo=T.month.values; YI=[np.where(T.year==y)[0] for y in range(2005,2024)]
P24=pd.read_csv(H+'/daily_profile.csv').relative_load.values; SIGMA,PHI=0.050571803789126915,0.7
noise=lfilter([1],[1,-PHI],np.random.default_rng(0).normal(0,SIGMA*np.sqrt(1-PHI**2),N))
DL=P24[(T-pd.Timedelta(hours=9)).hour.values]*(1+noise); DL/=DL.mean()
def shapes():
    g=pd.read_csv(DATA+'/public_monthly_generation.csv'); g=g[g.year.isin([2019,2020,2021])&g.name.isin(C)]
    s=g.groupby(['name','month']).service_area_generation_mwh.mean().unstack(); s=s.div(s.mean(axis=1),axis=0); med=s.dropna().median()
    s=s.fillna(med); return s.div(s.mean(axis=1),axis=0)
num=lambda x:float(x) if x not in('','NA') else 0.
def inputs():
    A={}
    for r in csv.DictReader(open(get(PCE,DATA+'/l3_pce.csv'),encoding='utf-8-sig')):
        if r['fiscal_year']=='2026': A.setdefault(r['community'].upper(),[]).append(r)
    I={}
    for c in C:
        R=A[SC.pce_name[c].upper()]; e,g,f,p=([num(r[k]) for r in R] for k in('diesel_kwh_generated','fuel_used_gallons','fuel_cost','peak_consumption_kw'))
        d=sorted({x for x in p if x>0},reverse=True); pk=d[1] if len(d)>1 and d[0]>1.5*d[1] else d[0]   # isolated high reading = misreported
        rat=lambda a,b:sum(x for x,y in zip(a,b) if x>0 and y>0)/sum(y for x,y in zip(a,b) if x>0 and y>0)
        I[c]=dict(mean=sum(e)/8760,pk=pk,kpg=rat(e,g),price=rat(f,g)); I[c]['lf']=min(.85,max(.4,I[c]['mean']/pk))
    med=st.median(v['kpg'] for v in I.values() if 9<=v['kpg']<=17)
    for v in I.values(): v['kpg']=v['kpg'] if 9<=v['kpg']<=17 else med
    return I
DP=ctypes.POINTER(ctypes.c_double);UP=ctypes.POINTER(ctypes.c_ubyte); lib=ctypes.CDLL(os.environ.get('MODEL_LIB',H+'/dispatch.so')); lib.sim4.argtypes=[ctypes.c_int,DP,DP,ctypes.c_double,UP,DP,ctypes.c_int,DP]+[ctypes.c_double]*8+[DP]
ON=np.ones(N,np.uint8); ONF=np.ones(N)
def sim(L,P,r,E,Pb,U,b,a=.007,av=ON):
    o=(ctypes.c_double*5)(); u=np.array(U,dtype=float); lib.sim4(N,L.ctypes.data_as(DP),P.ctypes.data_as(DP),r,av.ctypes.data_as(UP),ONF.ctypes.data_as(DP),len(u),u.ctypes.data_as(DP),.30,E,Pb,.949,.949,1.,a,b,o); return list(o)
def load(s,mean,lf):
    mk=lambda k:(lambda x:x/x.mean())(s[mo-1]*np.clip(1+k*(DL-1),.3,None)); lo,hi=.05,3.
    for _ in range(20):
        k=(lo+hi)/2; x=mk(k)
        if np.mean([x[i].max() for i in YI])>1/lf: hi=k
        else: lo=k
    return np.ascontiguousarray(mk(k)*mean),k
CRF=lambda r,n:r/(1-(1+r)**-n); APV=4500*(CRF(.05,25)+.01); AB=1500*(CRF(.05,12)+.02)
OPT={'none':(0,0),'1x/0h':(1,0),'2x/0h':(2,0),'2x/2h':(2,2),'3x/4h':(3,4)}
def main():
    I=inputs(); S=shapes(); e=list(EU.index); pk=np.array([I[c]['pk'] for c in e]); reg=np.polyfit(np.log(SC.inst_kw[e].values/pk),np.log(EU.smallest_kw.values.astype(float)/pk),1)
    def one(c):
        i=I[c]; m,pk=i['mean'],i['pk']; P=pv(c); L,k=load(S.loc[c].values,m,i['lf'])
        if c in EU.index: U=[float(x) for x in str(EU.units_kw[c]).split(',')]
        else: s=float(np.exp(np.polyval(reg,np.log(SC.inst_kw[c]/pk)))); U=[s*pk]*min(6,max(2,int(np.ceil(1.6/s))+1))
        b=max((L.sum()/i['kpg']-sim(L,P*0,0,0,0,U,0.)[0])/L.sum(),.02); base=sim(L,P,0,0,0,U,b)[0]; out=[]
        for n,W in(('existing',U),('small',U if min(U)<=.6*pk+1e-9 else [.6*pk]+U)):
            for o,(r,h) in OPT.items():
                x=sim(L,P,r*m,h*m,pk if h else 0,W,b); g=(base-x[0])/19; be=(APV*r*m+AB*h*m)/g if r and g>0 else (np.inf if r else np.nan)
                out.append(dict(community=c,src=EU.source[c] if c in EU.index else 'imputed',units=n,s=min(U)/pk,k=k,opt=o,save=100*(1-x[0]/base),under_h=x[4]/19,curt=100*x[3]/(P.sum()*r*m) if r else np.nan,off_h=x[2]/19,be=be,pays=bool(be<i['price'])))
        return out
    with ThreadPoolExecutor(8) as X: t=pd.DataFrame([r for q in X.map(one,C) for r in q])
    t.to_csv('results.csv',index=False); print(t.groupby(['units','opt'])[['save','curt','be']].median().round(2)); print(t[t.units=='existing'].groupby('opt').pays.sum())
if __name__=='__main__': main()
