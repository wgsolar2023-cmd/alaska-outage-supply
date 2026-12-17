# Writes the result tables whose driver calls were run interactively before. Run after run_v06_cells.py in the same session.
with ThreadPoolExecutor(4) as X: LK=list(X.map(look_one,C59))
RL=pd.DataFrame([r for o,t in LK for r in o]); RL.to_csv('lookahead_rule.csv',index=False)
pd.DataFrame([dict(community=c,opt=o,q=q,month=mth,hour=hr,floor_8h=round(float(t8[mth,hr]),4),floor_24h=round(float(t24[mth,hr]),4))
              for c,(_,tabs) in zip(C59,LK) for (o,q),(t8,t24) in tabs.items() for mth in range(1,13) for hr in range(24)]).to_csv('lookahead_tables.csv',index=False)
def paired(g):   # 3x/4h: fuel-saving cost of each table against a fixed seasonal floor of equal coverage of the target
    g=g.set_index('policy'); cost=g.save['none']-g.save; fx=['none','winter90']+[f'split{k}' for k in (20,40,60,80,100)]
    xs=g.target[fx].values; ys=cost[fx].values; k=np.argsort(xs); row={}
    for p in ('table_q50','table_q80','table_q95','table_q100','oracle'):   # no extrapolation: a target outside the range of the seven fixed settings gives no gain
        t=g.target[p]; inr=xs.min()<=t<=xs.max()
        row[p+'_gain']=float(np.interp(t,xs[k],ys[k]))-cost[p] if inr else np.nan; row[p+'_target']=t; row[p+'_cost']=cost[p]
    row.update(split100_cost=cost['split100'],split100_target=g.target['split100'],t100_vs_s100=cost['split100']-cost['table_q100'],novmar_floor_t100=g.floor_novmar['table_q100'],novmar8_t100=g.novmar8['table_q100'])
    return row
pd.DataFrame([dict(community=c,**paired(g)) for c,g in RL[RL.opt=='3x/4h'].groupby('community',sort=False)]).to_csv('lookahead_paired.csv',index=False)
def discrete(c,g):   # without interpolation: the fixed setting with the highest fuel saving among those whose coverage is at least that of the table
    g=g.set_index('policy'); fx=g.loc[['none','winter90']+[f'split{k}' for k in (20,40,60,80,100)]]; out=[]
    for p in ('table_q50','table_q80','table_q95','table_q100','oracle'):
        h=fx[fx.target>=g.target[p]].sort_values('save',ascending=False)
        out.append(dict(community=c,policy=p,target=g.target[p],max_fixed_target=fx.target.max(),best_fixed=h.index[0] if len(h) else '',
                        discrete_gain=g.save[p]-h.save.iloc[0] if len(h) else np.nan,excess_coverage=h.target.iloc[0]-g.target[p] if len(h) else np.nan))
    return out
pd.DataFrame([r for c,g in RL[RL.opt=='3x/4h'].groupby('community',sort=False) for r in discrete(c,g)]).to_csv('lookahead_discrete.csv',index=False)
with ThreadPoolExecutor(4) as X: pd.DataFrame([r for q in X.map(sens_one,C59) for r in q]).to_csv('sensitivity.csv',index=False)
pd.DataFrame([pce_one(c) for c in C59]).to_csv('pce_share_price.csv',index=False)
with ThreadPoolExecutor(4) as X: pd.DataFrame([r for q in X.map(eff_one,C59) for r in q]).to_csv('efficiency_86.csv',index=False)
pd.DataFrame([r for c in ('Kaltag','Nulato') for r in case_one(c)]).to_csv('case_kaltag_nulato.csv',index=False)
_p,_e=POL3,EFFS; POL3,EFFS=POL4,(('86%',ED86),)      # Northwest Arctic Borough villages: tendered usable energy at 86% round trip, with an 80% winter floor added
pd.DataFrame([r for c in ('Kiana','Noorvik','Ambler') for r in case_one(c)]).to_csv('case_nab_fy27.csv',index=False); POL3,EFFS=_p,_e
# Tables 1 and 2 of the manuscript: medians across the 59 plants
RES=pd.read_csv('reserve_islanding.csv'); SP=pd.read_csv('split_policy.csv')
def line(g,gs):
    return {'Fuel saving (%)':round(g.save.median(),1),'Fleet saving (k gal/yr)':int(round(g.gal_saved.sum()/1000)),'Summer 24 h (%)':round(gs.cov24_charge.median(),1),'Winter 4 h (%)':round(g.cov4_bat.median(),1),'Winter 8 h (%)':round(g.cov8_charge.median(),1)}
T1=[]
for o in ('2x/2h','3x/4h'):
    R=RES[(RES.opt==o)&(RES.share==.25)]; S=SP[(SP.opt==o)&(SP.share==.25)]
    sel=[('No floor (dispatch of [21])',R,'all',0.)]+[(f'{int(100*x)}% all year',R,'all',x) for x in (.2,.4,.6,1.)]+[('90% Nov–Mar, none Apr–Oct',R,'winter',.9)]+[(f'90% Nov–Mar, {int(100*x)}% Apr–Oct',S,'split',x) for x in (.4,.6)]
    for nm,D,pol,x in sel:
        d=D[(D.policy==pol)&np.isclose(D.floor,x)]; T1.append({'Option':o,'Reserve floor':nm,**line(d[d.season=='winter'],d[d.season=='summer'])})
pd.DataFrame(T1).to_csv('table1_reserve_policies.csv',index=False)
T2=[]
for sh in (.1,.25,.5):
    for o in ('2x/2h','3x/4h'):
        for nm,D,pol,x in (('No floor (dispatch of [21])',RES,'all',0.),('90% Nov–Mar, 40% Apr–Oct',SP,'split',.4)):
            d=D[(D.opt==o)&np.isclose(D.share,sh)&(D.policy==pol)&np.isclose(D.floor,x)]; w,s=d[d.season=='winter'],d[d.season=='summer']
            T2.append({'Critical load (% of plant load)':int(100*sh),'Option':o,'Reserve floor':nm,'Summer 24 h (%)':round(s.cov24_charge.median(),1),'Summer 72 h (%)':round(s.cov72_charge.median(),1),'Winter 4 h (%)':round(w.cov4_bat.median(),1),'Winter 8 h (%)':round(w.cov8_charge.median(),1)})
pd.DataFrame(T2).to_csv('table2_critical_share.csv',index=False)
