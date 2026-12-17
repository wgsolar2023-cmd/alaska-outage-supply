# Test with metered whole-village load (Mountain Village, St. Mary's). Run after setup23.py, sens23.py, run_res_cells.py, run_v03_cells.py, run_v06_cells.py in the same session.
# Inputs: 15-minute station totalizer series exported from the MiGRIDS workbooks (columns GMT, kWh, event; GMT labels at interval end) as mv_station.csv and sm_station.csv in data/;
# PVGIS series pv_Mountain_Village.csv (62.0856, -163.7294) and pv_St_Marys.csv (62.0531, -163.1658) fetched as in fetch_pv.sh.
def hourly(f):
    d=pd.read_csv(f,parse_dates=['GMT']); d['h']=(d.GMT-pd.Timedelta(minutes=15)).dt.floor('h')
    g=d.groupby('h').agg(kw=('kWh','sum'),n=('kWh','size'),ev=('event',lambda x:(x==2).sum())); g=g[g.n==4]
    assert len(pd.date_range(g.index[0],g.index[-1],freq='h'))==len(g); return g
Tix=pd.Series(np.arange(M.N),index=M.T)
s_med=float(np.median(EU.smallest_kw.values.astype(float)/np.array([I0[x]['pk'] for x in EU.index])))
SITES={'Mountain Village':dict(g=hourly(W+'/data/mv_station.csv'),pv='Mountain_Village',kpg=2318434/165097),"St. Mary's":dict(g=hourly(W+'/data/sm_station.csv'),pv='St_Marys',kpg=2707509/223534)}
def build(name):
    S_=SITES[name]; g=S_['g']; i0=int(Tix[g.index[0]]); n=len(g); sl=slice(i0,i0+n); Lm=np.ascontiguousarray(g.kw.values.astype(float))
    loc=g.index-pd.Timedelta(hours=9); mth=loc.month.values; ym=loc.year.values*100+mth
    okpk=Lm<=600 if name.startswith('St') else np.ones(n,bool)
    mm=pd.Series(Lm).groupby(mth).mean(); mean=float(mm.mean()); pk=float(Lm[okpk].max()); lf=min(.85,max(.4,mean/pk))
    La_full,k=M.load((mm/mm.mean()).values,mean,lf); La=La_full[sl].copy()
    for v in np.unique(ym):
        j=ym==v; La[j]*=Lm[j].mean()/La[j].mean()
    f=f"{W}/data/pv_{S_['pv']}.csv"; P=(np.array([float(l.split(',')[1]) for l in open(f) if l[:2]=='20'])/1000)[sl].copy()
    U=[s_med*pk]*min(6,max(2,int(np.ceil(1.6/s_med))+1))
    return dict(Lm=Lm,La=np.ascontiguousarray(La),P=np.ascontiguousarray(P),mean=mean,pk=pk,U=U,mth=mth,hr=loc.hour.values,n=n,kpg=S_['kpg'],loc=loc)
D={k:build(k) for k in SITES}
def run_site(name):
    d=D[name]; n=d['n']; ones=np.ones(n); z0=np.zeros(n); m=d['mean']; pk=d['pk']; U=d['U']; out=[]
    ST_=n-HMAX+1; win=np.isin(d['mth'],[11,12,1,2,3]); se={'DJF':np.isin(d['mth'][:ST_],[12,1,2]),'JJA':np.isin(d['mth'][:ST_],[6,7,8])}
    POL=(('none',z0),('winter90',np.where(win,.9,0.)),('split40',np.where(win,.9,.4)))
    for tag,L in(('measured',d['Lm']),('model',d['La'])):
        f0=g_simr(L,d['P']*0,0.,1e-9,0.,U,0.,z0,ones)[0][0]; b=max((L.sum()/d['kpg']-f0)/L.sum(),.02); base=g_simr(L,d['P'],0.,1e-9,0.,U,b,z0,ones)[0][0]
        for o,r,h in(('2x/2h',2,2),('3x/4h',3,4)):
            for pn,fl in POL:
                z,soc=g_simr(L,d['P'],r*m,h*m,pk,U,b,fl,ones)
                for sh in(.10,.25,.50):
                    Dd=[g_isl(L,d['P'],r*m,soc,sh,h*m,pk,md) for md in(0,2)]
                    out.append(dict(village=name,load=tag,opt=o,policy=pn,share=sh,b=b,base_gal_yr=base/n*8760,save=100*(1-z[0]/base),soc_djf=100*soc[np.isin(d['mth'],[12,1,2])].mean()/(h*m),
                        djf4_bat=100*np.mean(Dd[0][se['DJF']]>=4),djf8=100*np.mean(Dd[1][se['DJF']]>=8),djf24=100*np.mean(Dd[1][se['DJF']]>=24),jja24=100*np.mean(Dd[1][se['JJA']]>=24),jja72=100*np.mean(Dd[1][se['JJA']]>=72),
                        djf_med_bat=float(np.median(Dd[0][se['DJF']])),jja_med=float(np.median(Dd[1][se['JJA']])),n_djf=int(se['DJF'].sum()),n_jja=int(se['JJA'].sum())))
    return out
pd.DataFrame(sum((run_site(k) for k in D),[])).to_csv('measured_load_test.csv',index=False)
# shape statistics of the measured and model loads (measured_load_shape.csv)
rows=[]
for k,d in D.items():
    for sn,ms in(('DJF',[12,1,2]),('JJA',[6,7,8]),('all',list(range(1,13)))):
        j=np.isin(d['mth'],ms)
        for tag,L in(('measured',d['Lm']),('model',d['La'])):
            x=pd.Series(L[j]); pf=x.groupby(d['hr'][j]).mean(); pf=pf/pf.mean()
            day=pd.Series(L[j]).groupby(np.asarray(d['loc'][j].date)).mean()
            rows.append(dict(village=k,season=sn,load=tag,mean_kw=x.mean(),peak_over_mean=x.max()/x.mean() if tag=='model' or not k.startswith('St') else x[x<=600].max()/x.mean(),p99_over_mean=x.quantile(.99)/x.mean(),prof_min=pf.min(),prof_max=pf.max(),hour_max=int(pf.idxmax()),hour_min=int(pf.idxmin()),cv_daily=day.std()/day.mean(),lag1=x.autocorr(1)))
pd.DataFrame(rows).to_csv('measured_load_shape.csv',index=False)
