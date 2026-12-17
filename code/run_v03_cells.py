# Run after setup23.py, sens23.py, run_res_cells.py in the same session.
# A: round-trip efficiency 86% (minimum in the TCC Nulato/Kaltag tender) against 90%. B: Kaltag and Nulato with the tendered sizes.
def simr2(L,P,r,E,Pb,U,b,fl,eff=.949,resh=1.,a=.007,fmn=.30):
    o=(ctypes.c_double*7)(); u=np.array(U,dtype=float); soc=np.zeros(M.N); fl=np.ascontiguousarray(fl,dtype=float)
    LR.simr(ctypes.c_int(M.N),L.ctypes.data_as(DP),P.ctypes.data_as(DP),ctypes.c_double(r),fl.ctypes.data_as(DP),M.ONF.ctypes.data_as(DP),ctypes.c_int(len(u)),u.ctypes.data_as(DP),
            ctypes.c_double(fmn),ctypes.c_double(E),ctypes.c_double(Pb),ctypes.c_double(eff),ctypes.c_double(eff),ctypes.c_double(resh),ctypes.c_double(a),ctypes.c_double(b),soc.ctypes.data_as(DP),o)
    return list(o),soc
def isl2(L,P,r,soc,c,E,Pb,mode,eff=.949,H=HMAX):
    d=np.zeros(M.N-H+1,np.uint8)
    LR.isl(ctypes.c_int(M.N),L.ctypes.data_as(DP),P.ctypes.data_as(DP),ctypes.c_double(r),soc.ctypes.data_as(DP),ctypes.c_double(c),ctypes.c_double(E),ctypes.c_double(Pb),
           ctypes.c_double(eff),ctypes.c_double(eff),ctypes.c_int(H),ctypes.c_int(mode),ctypes.c_int(1),d.ctypes.data_as(UB)); return d
POL3=(('none',np.zeros(M.N)),('winter90',np.where(WIN,.9,0.)),('split40',np.where(WIN,.9,.4)))
def rows_for(tag,L,P,pvk,E,Pb,U,b,base,effs,shares=SHARES,extra=None):
    out=[]
    for en,eff in effs:
        for pn,fl in POL3:
            z,soc=simr2(L,P,pvk,E,Pb,U,b,fl,eff)
            for sh in shares:
                D=[isl2(L,P,pvk,soc,sh,E,Pb,md,eff) for md in (0,1,2)]
                row=dict(extra or {},**dict(community=tag,rte=en,policy=pn,share=sh,save=100*(1-z[0]/base),gal_saved=(base-z[0])/19,base_gal=base/19,soc_djf=soc[:len(LMO)][SEAS['winter']].mean()/E))
                for sn in('summer','winter'):
                    for md,d in zip(('bat','direct','charge'),D):
                        for hh in HS: row[f'{sn}_cov{hh}_{md}']=100*np.mean(d[SEAS[sn]]>=hh)
                    row[f'{sn}_med_charge']=float(np.median(D[2][SEAS[sn]])); row[f'{sn}_med_bat']=float(np.median(D[0][SEAS[sn]]))
                out.append(row)
    return out
EFFS=(('90%',.949),('86%',.86**.5))
def eff_one(c):
    i,pk,m,P,L,U,b,base=base_of(c); out=[]
    for o,r,h in CONF: out+=rows_for(c,L,P,r*m,h*m,pk,U,b,base,EFFS,shares=(.25,),extra=dict(opt=o))
    return out
# ---- B: case villages (not in the 59-plant sample)
CASE={'Kaltag':dict(pce='KALTAG',units=[224.,224.,325.],pv=299.88,bess=[450.],pb=500.),
      'Nulato':dict(pce='NULATO',units=[250.,376.,376.],pv=456.9,bess=[630.,450.],pb=500.)}
def case_inputs(c):
    R=A[CASE[c]['pce']]; ee,gg,pp=([M.num(r[k]) for r in R] for k in('diesel_kwh_generated','fuel_used_gallons','peak_consumption_kw'))
    d=sorted({x for x in pp if x>0},reverse=True); pk=d[1] if len(d)>1 and d[0]>1.5*d[1] else d[0]
    kpg=sum(x for x,y in zip(ee,gg) if x>0 and y>0)/sum(y for x,y in zip(ee,gg) if x>0 and y>0); m=sum(ee)/8760
    return m,pk,kpg,len(R)
def case_one(c):
    m,pk,kpg,nm=case_inputs(c); lf=min(.85,max(.4,m/pk)); Sh,_=shapes_fixed([c])
    f=f"{M.DATA}/pv_{c}.csv"; P=np.array([float(l.split(',')[1]) for l in open(f) if l[:2]=='20'])/1000
    L,k=M.load(Sh.loc[c].values,m,lf); U=CASE[c]['units']
    b=max((L.sum()/kpg-M.sim(L,P*0,0,0,0,U,0.)[0])/L.sum(),.02); base=M.sim(L,P,0,0,0,U,b)[0]; out=[]
    pvonly=100*(1-M.sim(L,P,CASE[c]['pv'],0,0,U,b)[0]/base)
    for E in CASE[c]['bess']:
        out+=rows_for(c,L,P,CASE[c]['pv'],E,min(CASE[c]['pb'],1e9),U,b,base,EFFS,extra=dict(bess_kwh=E,pv_kwdc=CASE[c]['pv'],mean_kw=m,peak_kw=pk,kwh_per_gal=kpg,months=nm,pv_yield=P.sum()/19,pv_only_save=pvonly,smallest_over_peak=min(U)/pk))
    return out
# ---- Northwest Arctic Borough RFP FY27-01 (BESS, usable AC energy) with FY26-04 PV modules. Kiana is in the 59-plant sample.
ED86=.86**.5
CASE.update({'Kiana':dict(pce='KIANA',units=[400.,400.,500.],pv=530.,bess=[1500./ED86],pb=750.),
             'Noorvik':dict(pce='NOORVIK',units=[376.,500.,750.],pv=590.,bess=[1500./ED86],pb=750.),
             'Ambler':dict(pce='AMBLER',units=[300.,400.,400.],pv=560.,bess=[1000./ED86],pb=500.)})
POL4=POL3+(('winter80',np.where(WIN,.8,0.)),)
