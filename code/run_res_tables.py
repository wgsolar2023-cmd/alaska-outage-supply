# Run after run_res_cells.py in the same session. Writes all result files of this study.
with ThreadPoolExecutor(4) as X: RR=list(X.map(one,C59))
RES=pd.DataFrame([r for o,h in RR for r in o]); HOD=pd.DataFrame([r for o,h in RR for r in h])
RES.to_csv('reserve_islanding.csv',index=False); HOD.to_csv('start_hour.csv',index=False)
with ThreadPoolExecutor(4) as X: SZ=pd.DataFrame([r for q in X.map(size,C59) for r in q])
SZ.to_csv('winter_battery_size.csv',index=False)
def need(g,col,target=95):
    g=g.sort_values('E_h'); ok=g[g[col]>=target]; return ok.E_h.iloc[0] if len(ok) else np.inf
NE=pd.DataFrame([dict(community=c,share=sh,mode=md,season=sn,**{f'E{hh}':need(g,f'cov{hh}') for hh in HS}) for (c,sh,md,sn),g in SZ.groupby(['community','share','mode','season'])])
NE.to_csv('battery_needed_95pct.csv',index=False)
def one_split(c):   # 90% floor Nov-Mar, x in Apr-Oct
    i,pk,m,P,L,U,b,base=base_of(c); out=[]
    for o,r,h in CONF:
        for x in (.2,.4,.6):
            z,soc=simr(L,P,r*m,h*m,pk,U,b,np.where(WIN,.9,x))
            for sh in SHARES:
                D=[isl(L,P,r*m,soc,sh,h*m,pk,md) for md in (0,1,2)]
                for sn,msk in SEAS.items():
                    row=dict(community=c,opt=o,policy='split',floor=x,save=100*(1-z[0]/base),gal_saved=(base-z[0])/19,base_gal=base/19,share=sh,season=sn)
                    for md,d in zip(('bat','direct','charge'),D):
                        for hh in HS: row[f'cov{hh}_{md}']=100*np.mean(d[msk]>=hh)
                    out.append(row)
    return out
with ThreadPoolExecutor(4) as X: SP=pd.DataFrame([r for q in X.map(one_split,C59) for r in q])
SP.to_csv('split_policy.csv',index=False)
