# Run after setup23.py, sens23.py, run_res_cells.py, run_v03_cells.py in the same session.
# A: month-by-hour reserve table (floor by month and hour from training years 2005-2013), tested on 2014-2023 against fixed floors and a perfect-foresight bound.
# B: sensitivities (flat critical load, PV at 0.7 and 0.45 of the model, battery at 80% capacity). C: PCE community-facility share and fuel price per plant.
LR=ctypes.CDLL(W+'/dispatch_res.so')
def g_simr(L,P,pvk,E,Pb,U,b,fl,cf,eff=.949,resh=1.,a=.007,fmn=.30):
    n=len(L); o=(ctypes.c_double*7)(); u=np.array(U,dtype=float); soc=np.zeros(n); fl=np.ascontiguousarray(fl,dtype=float); L=np.ascontiguousarray(L); P=np.ascontiguousarray(P); cf=np.ascontiguousarray(cf)
    LR.simr(ctypes.c_int(n),L.ctypes.data_as(DP),P.ctypes.data_as(DP),ctypes.c_double(pvk),fl.ctypes.data_as(DP),cf.ctypes.data_as(DP),ctypes.c_int(len(u)),u.ctypes.data_as(DP),
            ctypes.c_double(fmn),ctypes.c_double(E),ctypes.c_double(Pb),ctypes.c_double(eff),ctypes.c_double(eff),ctypes.c_double(resh),ctypes.c_double(a),ctypes.c_double(b),soc.ctypes.data_as(DP),o)
    return list(o),soc
def g_isl(L,P,pvk,soc,c,E,Pb,mode,eff=.949,H=HMAX):
    n=len(L); d=np.zeros(n-H+1,np.uint8); L=np.ascontiguousarray(L); P=np.ascontiguousarray(P); soc=np.ascontiguousarray(soc)
    LR.isl(ctypes.c_int(n),L.ctypes.data_as(DP),P.ctypes.data_as(DP),ctypes.c_double(pvk),soc.ctypes.data_as(DP),ctypes.c_double(c),ctypes.c_double(E),ctypes.c_double(Pb),
           ctypes.c_double(eff),ctypes.c_double(eff),ctypes.c_int(H),ctypes.c_int(mode),ctypes.c_int(1),d.ctypes.data_as(UB)); return d
def g_need(L,P,pvk,c,E,Pb,H,eff=.949):
    n=len(L); out=np.full(n,np.nan); fg=np.zeros(n,np.uint8); L=np.ascontiguousarray(L); P=np.ascontiguousarray(P)
    LR.need(ctypes.c_int(n),L.ctypes.data_as(DP),P.ctypes.data_as(DP),ctypes.c_double(pvk),ctypes.c_double(c),ctypes.c_double(E),ctypes.c_double(Pb),ctypes.c_double(eff),ctypes.c_double(eff),ctypes.c_int(H),out.ctypes.data_as(DP),fg.ctypes.data_as(UB)); return out,fg
TMO=TL.month.values; THR=TL.hour.values; TYR=TL.year.values
I0T=int(np.argmax(TYR>=2014)); TR=slice(0,I0T); TE=slice(I0T,M.N); NT=M.N-I0T
MOT=TMO[TE]; HRT=THR[TE]; WINT=np.isin(MOT,[11,12,1,2,3]); ST=NT-HMAX+1
SEAT={'winter':np.isin(MOT[:ST],[12,1,2]),'summer':np.isin(MOT[:ST],[6,7,8]),'novmar':WINT[:ST],'aproct':~WINT[:ST]}
def table(need,E,q,H):
    """Floor fraction by local month and hour: quantile q of the training-year need, as a share of capacity."""
    nd=need[TR].copy(); nd[I0T-H+1:]=np.nan; ok=~np.isnan(nd); tab=np.zeros((13,24))      # only starts whose H-hour window ends inside the training years
    for mth in range(1,13):
        for hr in range(24):
            k=ok&(TMO[TR]==mth)&(THR[TR]==hr); tab[mth,hr]=min(1.,np.quantile(nd[k],q)/E)
    return tab
def shift(f): g=np.empty_like(f); g[:-1]=f[1:]; g[-1]=f[-1]; return g      # the floor applied during hour t must hold at the start of hour t+1
QS=(.5,.8,.95,1.)
def look_one(c,share=.25):
    i,pk,m,P,L,U,b,_=base_of(c); out=[]; tabs={}
    Lt,Pt,cft=L[TE].copy(),P[TE].copy(),M.ONF[TE].copy()
    base=g_simr(Lt,Pt,0.,0.,0.,U,b,np.zeros(NT),cft)[0][0]
    for o,r,h in CONF:
        E=h*m; pvk=r*m
        nd={H:g_need(L,P,pvk,share,E,pk,H)[0] for H in (8,24)}
        pol={'none':np.zeros(NT),'winter90':np.where(WINT,.9,0.)}
        for x in (.2,.4,.6,.8,1.): pol[f'split{int(100*x)}']=np.where(WINT,.9,x)
        for q in QS:
            t8,t24=table(nd[8],E,q,8),table(nd[24],E,q,24); tabs[(o,q)]=(t8,t24)
            f8=t8[TMO,THR]; f24=t24[TMO,THR]
            pol[f'table_q{int(100*q)}']=shift(np.where(np.isin(TMO,[11,12,1,2,3]),f8,f24))[TE]      # target: 8 h in Nov-Mar, 24 h in Apr-Oct
            pol[f'table24_q{int(100*q)}']=shift(f24)[TE]
        orc=np.where(np.isin(TMO,[11,12,1,2,3]),np.nan_to_num(nd[8],nan=E),np.nan_to_num(nd[24],nan=E))/E
        pol['oracle']=shift(np.minimum(orc,1.))[TE]
        for pn,fl in pol.items():
            z,soc=g_simr(Lt,Pt,pvk,E,pk,U,b,fl,cft)
            D2=g_isl(Lt,Pt,pvk,soc,share,E,pk,2); D0=g_isl(Lt,Pt,pvk,soc,share,E,pk,0)
            row=dict(community=c,opt=o,share=share,policy=pn,save=100*(1-z[0]/base),gal_saved=(base-z[0])/10,floor_mean=float(fl.mean()),floor_aproct=float(fl[~WINT].mean()),floor_novmar=float(fl[WINT].mean()),
                     summer24=100*np.mean(D2[SEAT['summer']]>=24),summer72=100*np.mean(D2[SEAT['summer']]>=72),aproct24=100*np.mean(D2[SEAT['aproct']]>=24),
                     winter4_bat=100*np.mean(D0[SEAT['winter']]>=4),winter8=100*np.mean(D2[SEAT['winter']]>=8),novmar8=100*np.mean(D2[SEAT['novmar']]>=8),
                     target=100*np.mean(np.where(SEAT['novmar'],D2>=8,D2>=24)))
            out.append(row)
    return out,tabs
def sens_one(c,share=.25):
    i,pk,m,P,L,U,b,base=base_of(c); out=[]; Lflat=np.full(M.N,m)
    for o,r,h in CONF:
        for tag,pf,ef,flat in (('base',1.,1.,False),('flat_load',1.,1.,True),('pv_0.70',.7,1.,False),('pv_0.45',.45,1.,False),('battery_80pct',1.,.8,False)):
            for pn,fl in POL3:
                z,soc=simr2(L,P,r*m*pf,h*m*ef,pk,U,b,fl); Lc=Lflat if flat else L
                D2=isl2(Lc,P,r*m*pf,soc,share,h*m*ef,pk,2); D0=isl2(Lc,P,r*m*pf,soc,share,h*m*ef,pk,0)
                out.append(dict(community=c,opt=o,case=tag,policy=pn,save=100*(1-z[0]/base),gal_saved=(base-z[0])/19,
                                summer24=100*np.mean(D2[SEAS['summer']]>=24),summer72=100*np.mean(D2[SEAS['summer']]>=72),winter4_bat=100*np.mean(D0[SEAS['winter']]>=4),winter8=100*np.mean(D2[SEAS['winter']]>=8),winter24=100*np.mean(D2[SEAS['winter']]>=24)))
    return out
def pce_one(c):
    R=A[SC.pce_name[c].upper()]; f=lambda k,rs=R:sum(M.num(r[k]) for r in rs); Rw=[r for r in R if r['calendar_month'] in('12','1','2')]
    pr=[M.num(r['most_recent_fuel_purch_price']) for r in R if M.num(r['most_recent_fuel_purch_price'])>0]
    return dict(community=c,months=len(R),sales_kwh=f('total_sales'),com_facil_share=100*f('com_facil_sold_to')/f('total_sales'),govt_share=100*f('govt_facil_sold_to')/f('total_sales'),
                com_facil_share_djf=100*f('com_facil_sold_to',Rw)/f('total_sales',Rw) if Rw and f('total_sales',Rw)>0 else np.nan,fuel_price=float(np.mean(pr)) if pr else np.nan)
