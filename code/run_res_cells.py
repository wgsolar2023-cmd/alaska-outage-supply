# Driver for the reserve and islanding runs. Run after: exec(open('setup23.py').read()); exec(open('sens23.py').read()); exec(open('run_res_cells.py').read())
# Same 59 plants, weather (PVGIS-ERA5 2005-2023), loads, units and dispatch as the companion study; adds a battery reserve floor and islanded supply.
import ctypes, zlib
C59=[c for c in C if c not in('Akiachak','Saint Paul','Newtok')]; assert len(C59)==59
e59=[c for c in e if c in C59]; pkv=np.array([I0[x]['pk'] for x in e59])
REG=np.polyfit(np.log(SC.inst_kw[e59].values/pkv),np.log(EU.smallest_kw[e59].values.astype(float)/pkv),1)
S,cov=shapes_fixed(C59)
def base_of(c):
    i,pk,m,P,L,k=setup(c); U,_=units_for(c,pk)
    b=max((L.sum()/i['kpg']-M.sim(L,P*0,0,0,0,U,0.)[0])/L.sum(),.02); return i,pk,m,P,L,U,b,M.sim(L,P,0,0,0,U,b)[0]
LR=ctypes.CDLL(W+'/dispatch_res.so'); DP,UP=M.DP,M.UP
UB=ctypes.POINTER(ctypes.c_ubyte)
def simr(L,P,r,E,Pb,U,b,fl,resh=1.,a=.007,fmn=.30):
    o=(ctypes.c_double*7)(); u=np.array(U,dtype=float); soc=np.zeros(M.N); fl=np.ascontiguousarray(fl,dtype=float)
    LR.simr(ctypes.c_int(M.N),L.ctypes.data_as(DP),P.ctypes.data_as(DP),ctypes.c_double(r),fl.ctypes.data_as(DP),M.ONF.ctypes.data_as(DP),ctypes.c_int(len(u)),u.ctypes.data_as(DP),
            ctypes.c_double(fmn),ctypes.c_double(E),ctypes.c_double(Pb),ctypes.c_double(.949),ctypes.c_double(.949),ctypes.c_double(resh),ctypes.c_double(a),ctypes.c_double(b),soc.ctypes.data_as(DP),o)
    return list(o),soc
HMAX=72
def isl(L,P,r,soc,c,E,Pb,mode,H=HMAX):
    d=np.zeros(M.N-H+1,np.uint8)
    LR.isl(ctypes.c_int(M.N),L.ctypes.data_as(DP),P.ctypes.data_as(DP),ctypes.c_double(r),soc.ctypes.data_as(DP),ctypes.c_double(c),ctypes.c_double(E),ctypes.c_double(Pb),
           ctypes.c_double(.949),ctypes.c_double(.949),ctypes.c_int(H),ctypes.c_int(mode),ctypes.c_int(1),d.ctypes.data_as(UB)); return d
TL=M.T-pd.Timedelta(hours=9); LMO=TL.month.values[:M.N-HMAX+1]; LHR=TL.hour.values[:M.N-HMAX+1]
SEAS={'winter':np.isin(LMO,[12,1,2]),'summer':np.isin(LMO,[6,7,8]),'year':np.ones(len(LMO),bool)}
WIN=np.isin(TL.month.values,[11,12,1,2,3])            # Nov-Mar, the operators' winter setting window
CONF=(('2x/2h',2,2),('3x/4h',3,4))
POL=[('all',x) for x in (0,.2,.4,.6,.8,1.)]+[('winter',x) for x in (.5,.8,.9,1.)]
SHARES=(.10,.25,.50); HS=(4,8,24,72)
def floor(kind,x): return np.full(M.N,x) if kind=='all' else np.where(WIN,x,0.)
def one(c):
    i,pk,m,P,L,U,b,base=base_of(c); out=[]; hod=[]
    for o,r,h in CONF:
        y=M.sim(L,P,r*m,h*m,pk,U,b)
        for kind,x in POL:
            z,soc=simr(L,P,r*m,h*m,pk,U,b,floor(kind,x))
            if kind=='all' and x==0: assert abs(z[0]-y[0])<1e-6*y[0]       # floor 0 reproduces the first paper's dispatch
            fr=dict(community=c,opt=o,policy=kind,floor=x,save=100*(1-z[0]/base),gal_saved=(base-z[0])/19,base_gal=base/19,off_h=z[2]/19,diesel_recharge_kwh=z[5]/19,
                    soc_mean=soc.mean()/(h*m),soc_djf=soc[:len(LMO)][SEAS['winter']].mean()/(h*m),soc_jja=soc[:len(LMO)][SEAS['summer']].mean()/(h*m))
            for sh in SHARES:
                D=[isl(L,P,r*m,soc,sh,h*m,pk,md) for md in (0,1,2)]
                for sn,msk in SEAS.items():
                    row=dict(fr,share=sh,season=sn)
                    for md,d in zip(('bat','direct','charge'),D):
                        dd=d[msk]; row[f'med_{md}']=float(np.median(dd))
                        for hh in HS: row[f'cov{hh}_{md}']=100*np.mean(dd>=hh)
                    row['gain_med']=float(np.median(D[2][msk].astype(int)-D[0][msk]))
                    out.append(row)
                if sh==.25 and kind=='all' and x in(0,.6,1.):
                    for sn in('summer','winter'):
                        for hr in range(24):
                            k_=SEAS[sn]&(LHR==hr); hod.append(dict(community=c,opt=o,floor=x,season=sn,hour=hr,cov24_charge=100*np.mean(D[2][k_]>=24),cov24_bat=100*np.mean(D[0][k_]>=24)))
    return out,hod
# Winter battery size: full battery (floor 1) with 2x PV and surplus charging, energy E in hours of mean load, Dec-Feb starts.
EGRID=(1,2,3,4,6,8,12,16,24,36,48)
def size(c):
    i,pk,m,P,L,U,b,base=base_of(c); out=[]; full=np.full(M.N,1.)
    for E in EGRID:
        soc=np.full(M.N,E*m)
        for sh in SHARES:
            for md,nm in ((0,'bat'),(2,'charge')):
                d=isl(L,P,2*m,soc,sh,E*m,pk,md)
                for sn in('winter','summer'):
                    dd=d[SEAS[sn]]; out.append(dict(community=c,E_h=E,share=sh,mode=nm,season=sn,**{f'cov{hh}':100*np.mean(dd>=hh) for hh in HS}))
    return out
