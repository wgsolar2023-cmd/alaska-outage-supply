# Second irradiance source. NSRDB Polar v4.0.0 (hourly GHI, DHI, air temperature; public AWS copy) for the plants north of 60 N, 2014-2023,
# converted to PV output for a south-facing 45-degree array and run through the same dispatch and islanding as the PVGIS-ERA5 series.
# Run after setup23.py, sens23.py, run_res_cells.py, run_v03_cells.py, run_v06_cells.py.
import pvlib
NS=pd.read_csv(W+'/nsrdb/sites.csv',index_col=0)
TU=pd.DatetimeIndex(T[TE]) if 'T' in globals() else None
def nsrdb_pv(c):
    g=[];d=[];ta=[];ti=[]
    for yr in range(2014,2024):
        z=np.load(f"{W}/nsrdb/{c.replace(' ','_')}_{yr}.npz",allow_pickle=True); g.append(z['ghi'].astype(float)); d.append(z['dhi'].astype(float)); ta.append(z['tair'].astype(float)); ti.append(pd.to_datetime(z['time']))
    idx=pd.DatetimeIndex(np.concatenate([t.values for t in ti])).tz_localize('UTC'); g=np.concatenate(g); d=np.concatenate(d); ta=np.concatenate(ta)
    if np.nanmax(np.abs(ta))>120: ta=ta/10.
    lat,lon=NS.glat[c],NS.glon[c]; sp=pvlib.solarposition.get_solarposition(idx,lat,lon); zen=sp.apparent_zenith.values; cz=np.cos(np.radians(zen))
    dni=np.where(cz>0.035,np.clip((g-d)/np.maximum(cz,0.035),0,1400),0.)
    poa=pvlib.irradiance.get_total_irradiance(45,180,sp.apparent_zenith,sp.azimuth,pd.Series(dni,idx),pd.Series(g,idx),pd.Series(d,idx),dni_extra=pvlib.irradiance.get_extra_radiation(idx),model='haydavies',albedo=0.2)['poa_global'].fillna(0).clip(lower=0)
    tc=pvlib.temperature.faiman(poa,pd.Series(ta,idx),1.0); p=(poa/1000.*(1-0.004*(tc-25.))*0.86).clip(lower=0)
    return p,pd.Series(g,idx)
def cmp_one(c):
    i,pk,m,P,L,U,b,_=base_of(c); Lt,Pv,cft=L[TE].copy(),P[TE].copy(),M.ONF[TE].copy()
    p,g=nsrdb_pv(c); tu=pd.DatetimeIndex(M.T[TE]).tz_localize('UTC') if pd.DatetimeIndex(M.T[TE]).tz is None else pd.DatetimeIndex(M.T[TE])
    pn=p.reindex(tu); miss=int(pn.isna().sum()); Pn=np.where(pn.isna(),Pv,pn.values)
    base=g_simr(Lt,Pv,0.,0.,0.,U,b,np.zeros(NT),cft)[0][0]; out=[]
    mo=tu.tz_convert('Etc/GMT+9').month
    row0=dict(community=c,lat=NS.lat[c],missing_hours=miss,yield_pvgis=Pv.sum()/10,yield_nsrdb=Pn.sum()/10,ratio=Pn.sum()/Pv.sum(),
              ratio_summer=Pn[np.isin(mo,[6,7,8])].sum()/Pv[np.isin(mo,[6,7,8])].sum(),ratio_spring=Pn[np.isin(mo,[3,4,5])].sum()/Pv[np.isin(mo,[3,4,5])].sum(),corr_daily=np.corrcoef(Pn.reshape(-1,24)[:NT//24].sum(1) if NT%24==0 else Pn[:NT//24*24].reshape(-1,24).sum(1),Pv[:NT//24*24].reshape(-1,24).sum(1))[0,1])
    for o,r,h in CONF:
        E=h*m; pvk=r*m
        for src,PP in (('pvgis',Pv),('nsrdb',Pn)):
            for pn_,fl in (('none',np.zeros(NT)),('winter90',np.where(WINT,.9,0.)),('split40',np.where(WINT,.9,.4))):
                z,soc=g_simr(Lt,PP,pvk,E,pk,U,b,fl,cft); D2=g_isl(Lt,PP,pvk,soc,.25,E,pk,2); D0=g_isl(Lt,PP,pvk,soc,.25,E,pk,0)
                out.append(dict(community=c,opt=o,source=src,policy=pn_,save=100*(1-z[0]/base),summer24=100*np.mean(D2[SEAT['summer']]>=24),summer72=100*np.mean(D2[SEAT['summer']]>=72),
                                winter4_bat=100*np.mean(D0[SEAT['winter']]>=4),winter8=100*np.mean(D2[SEAT['winter']]>=8)))
    return row0,out
# writes nsrdb_yield.csv (one row per plant) and nsrdb_compare.csv (dispatch and islanding with each source)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(2) as ex: RR=list(ex.map(cmp_one,list(NS.index)))
pd.DataFrame([r for r,_ in RR]).to_csv('nsrdb_yield.csv',index=False); pd.DataFrame([x for _,o in RR for x in o]).to_csv('nsrdb_compare.csv',index=False)
