# sensitivity cases, built on setup23 (exec'd first)
import json
DAYS=np.array([31,28.25,31,30,31,30,31,31,30,31,30,31])
def shapes_fixed(cs):
    g=pd.read_csv(M.DATA+'/public_monthly_generation.csv'); g=g[g.year.isin([2019,2020,2021])&g.name.isin(cs)]
    g=g.groupby(['name','year','month']).service_area_generation_mwh.sum().reset_index()   # sum fuel rows first
    s=g.groupby(['name','month']).service_area_generation_mwh.mean().unstack()
    s=s.div(DAYS[np.asarray(s.columns,dtype=int)-1],axis=1)            # monthly energy -> mean power
    cov=s.notna().sum(axis=1); s=s.div(s.mean(axis=1),axis=0); med=s.dropna().median(); s=s.fillna(med); return s.div(s.mean(axis=1),axis=0),cov
_T2={}
def t2m_daily_cold(c):
    if c not in _T2:
        t=np.array([float(l.split(',')[4]) for l in open(M.DATA+'/pv_'+c.replace(' ','_')+'.csv') if l[:2]=='20']); dm=t.reshape(-1,24).mean(1); _T2[c]=np.repeat(dm<0,24)
    return _T2[c]
CH=pd.read_csv(W+'/chugach_shape.csv',index_col=0); MF=CH.month_factor.values; DAY=CH.drop(columns='month_factor').values
tl=M.T-pd.Timedelta(hours=9); HR,TM=tl.hour.values,tl.month.values
def _ratio(d): return d[[11,0,1]].mean(0).max()/d[[11,0,1]].mean(0).min()
def stretch(target):
    lo,hi=1.,4.
    for _ in range(50):
        f=(lo+hi)/2
        if _ratio(1+f*(DAY-1))<target: lo=f
        else: hi=f
    return 1+f*(DAY-1)
SHP={'chugach':DAY,'chart_1.54':stretch(1.54),'chart_1.70':stretch(1.70)}
def load_k(s,mean,k): x=s[M.mo-1]*np.clip(1+k*(M.DL-1),.3,None); return np.ascontiguousarray(x/x.mean()*mean)
def simn(n,L,P,r,E,Pb,U,b,a=.007,av=None,fmn=.30):
    av=np.ones(n,np.uint8) if av is None else av; one=np.ones(n)
    o=(ctypes.c_double*5)(); u=np.array(U,dtype=float)
    M.lib.sim4(n,L.ctypes.data_as(M.DP),P.ctypes.data_as(M.DP),r,av.ctypes.data_as(M.UP),one.ctypes.data_as(M.DP),len(u),u.ctypes.data_as(M.DP),fmn,E,Pb,.949,.949,1.,a,b,o); return list(o)
CASES=['base','snow','pv85','w0514','w1523','a004','a010','amp05','amp15','uncal','allunits','oponly','nm','oa','chugach','chart_1.54','chart_1.70','fmn20','fmn40','rawpk']
def sens(c,Sh,cases=CASES,recal_a=True):
    i=dict(I0[c]); m=i['mean']; P0=M.pv(c); out=[]
    for cs in cases:
        pk=RAW[c] if cs=='rawpk' else i['pk']; lf=min(.85,max(.4,m/pk))
        L,k=M.load(Sh.loc[c].values,m,lf); P=P0.copy(); U,_=units_for(c,pk); a=.007; fmn=.30; idx=np.arange(M.N); av=None
        if cs=='snow': P=np.where(t2m_daily_cold(c),P*.5,P)
        if cs=='pv85': P=P*.85
        if cs in('w0514','w1523'): idx=np.where((M.T.year<=2014) if cs=='w0514' else (M.T.year>=2015))[0]
        if cs=='a004': a=.004
        if cs=='a010': a=.010
        if cs=='amp05': L=load_k(Sh.loc[c].values,m,k*.5)
        if cs=='amp15': L=load_k(Sh.loc[c].values,m,k*1.5)
        if cs=='uncal': L=load_k(Sh.loc[c].values,m,1.0)
        if cs=='allunits' and c in EU.index and UNITS.source[c]=='AEA 2021' and isinstance(UNITS.aea_units_kw[c],str): U=sorted(float(x) for x in UNITS.aea_units_kw[c].split(','))
        if cs=='oponly' and c in EU.index and UNITS.source[c]=='AEA 2021' and isinstance(UNITS.aea_status[c],str):
            uu=[float(x) for x in str(UNITS.aea_units_kw[c]).split(',')]; st=UNITS.aea_status[c].split(','); op=sorted(x for x,s_ in zip(uu,st) if s_ in('OP','SB'))
            if op: U=op
        if cs in('nm','oa'): mons=[11,12,1,2,3] if cs=='nm' else [10,11,12,1,2,3,4]; av=(~np.isin(M.mo,mons)).astype(np.uint8)
        if cs in SHP: d=SHP[cs]; x=MF[M.mo-1]*d[TM-1,HR]*(1+M.noise); L=np.ascontiguousarray(x/x.mean()*m)
        if cs=='fmn20': fmn=.20
        if cs=='fmn40': fmn=.40
        n=len(idx); Ls=np.ascontiguousarray(L[idx]); Ps=np.ascontiguousarray(P[idx]); avs=None if av is None else np.ascontiguousarray(av[idx])
        f0=lambda LL,PP,r,E,Pb,UU,bb,aa=a,avv=None: simn(n,LL,PP,r,E,Pb,UU,bb,aa,avv,fmn)
        b=max((Ls.sum()/i['kpg']-f0(Ls,Ps*0,0,0,0,U,0.,a if recal_a else .007)[0])/Ls.sum(),.02); base=f0(Ls,Ps,0,0,0,U,b)[0]
        unserved=np.maximum(Ls-sum(U),0).sum()/Ls.sum()
        for o,(r,h) in (('1x/0h',(1,0)),('2x/2h',(2,2)),('3x/4h',(3,4))):
            x=f0(Ls,Ps,r*m,h*m,pk if h else 0,U,b,a,avs); out.append(dict(community=c,case=cs,opt=o,save=100*(1-x[0]/base),unserved=unserved,s=min(U)/pk))
    return out
def runsens(cs_list,Sh,**kw):
    with ThreadPoolExecutor(8) as X: return pd.DataFrame([r for q in X.map(lambda c:sens(c,Sh,**kw),cs_list) for r in q])
