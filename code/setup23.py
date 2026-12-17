import os,sys,csv,numpy as np,pandas as pd,importlib
W=os.environ.get('MODEL_HOME',os.getcwd()); os.chdir(W); os.environ['MODEL_DATA']=W+'/data'; sys.path.insert(0,W)
import run_model as M
from scipy.stats import spearmanr
from concurrent.futures import ThreadPoolExecutor
I0=M.inputs(); S=M.shapes(); EU=M.EU; SC=M.SC; C=list(M.C); e=list(EU.index)
A={}
for r in csv.DictReader(open(W+'/data/l3_pce.csv',encoding='utf-8-sig')):
    if r['fiscal_year']=='2026': A.setdefault(r['community'].upper(),[]).append(r)
RAW={c:max(M.num(r['peak_consumption_kw']) for r in A[SC.pce_name[c].upper()]) for c in C}
SIX=['Goodnews Bay','McGrath','Nelson Lagoon','Old Harbor','Pilot Station','Russian Mission']
UNITS=pd.read_csv(W+'/units.csv',index_col=0)
OPT=dict(M.OPT); OPT['3x/0h']=(3,0)
_pkv=np.array([I0[x]['pk'] for x in e]); REG=np.polyfit(np.log(SC.inst_kw[e].values/_pkv),np.log(EU.smallest_kw.values.astype(float)/_pkv),1)
def units_for(c,pk):
    if c in EU.index: return [float(x) for x in str(EU.units_kw[c]).split(',')],False
    s=float(np.exp(np.polyval(REG,np.log(SC.inst_kw[c]/pk)))); return [s*pk]*min(6,max(2,int(np.ceil(1.6/s))+1)),True
def setup(c,pkmode='clean',pkscale=1.0):
    i=dict(I0[c]); pk=(RAW[c] if pkmode=='raw' else i['pk'])*pkscale; m=i['mean']; lf=min(.85,max(.4,m/pk))
    P=M.pv(c); L,k=M.load(S.loc[c].values,m,lf); return i,pk,m,P,L,k
def run(c,pkmode='clean',units_override=None,pkscale=1.0,opts=OPT,fmn=None,unit_frac=.6):
    i,pk,m,P,L,k=setup(c,pkmode,pkscale)
    U,imp=units_for(c,pk)
    if units_override is not None: U=units_override
    if fmn is not None: M_sim=lambda *a,**kw: simf(*a,fmn=fmn,**kw)
    else: M_sim=M.sim
    b_raw=(L.sum()/i['kpg']-M_sim(L,P*0,0,0,0,U,0.)[0])/L.sum(); b=max(b_raw,.02); base=M_sim(L,P,0,0,0,U,b)[0]; out=[]
    unserved=np.maximum(L-sum(U),0).sum()/19
    for n,Wl in(('existing',U),('small',U if min(U)<=unit_frac*pk+1e-9 else [unit_frac*pk]+U)):
        for o,(r,h) in opts.items():
            x=M_sim(L,P,r*m,h*m,pk if h else 0,Wl,b); g=(base-x[0])/19
            be=(M.APV*r*m+M.AB*h*m)/g if r and g>0 else (np.inf if r else np.nan)
            out.append(dict(community=c,units=n,s=min(U)/pk,opt=o,save=100*(1-x[0]/base),curt=100*x[3]/(P.sum()*r*m) if r else np.nan,under_h=x[4]/19,be=be,pays=bool(be<i['price']),
                            unserved_kwh=unserved,load_kwh=L.sum()/19,b_raw=b_raw,b_floor=b_raw<.02,imputed=imp,k=k,lf=min(.85,max(.4,m/pk)),lf_rep=m/pk,peak_target=pk,peak_model=np.mean([L[ix].max() for ix in M.YI])))
    return out
import ctypes
def simf(L,P,r,E,Pb,U,b,a=.007,av=None,fmn=.30):
    av=M.ON if av is None else av
    o=(ctypes.c_double*5)(); u=np.array(U,dtype=float)
    M.lib.sim4(M.N,L.ctypes.data_as(M.DP),P.ctypes.data_as(M.DP),r,av.ctypes.data_as(M.UP),M.ONF.ctypes.data_as(M.DP),len(u),u.ctypes.data_as(M.DP),fmn,E,Pb,.949,.949,1.,a,b,o); return list(o)
def runall(cs=None,**kw):
    cs=cs or C
    with ThreadPoolExecutor(8) as X: return pd.DataFrame([r for q in X.map(lambda c:run(c,**kw),cs) for r in q])
