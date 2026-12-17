# Bootstrap interval of the median gain across plants (stand-alone; reads lookahead_paired.csv). Plants whose target lies outside the fixed settings' range (NaN) are left out.
import numpy as np, pandas as pd
PB=pd.read_csv('lookahead_paired.csv'); rows=[]
for k in('table_q95_gain','table_q100_gain','oracle_gain'):
    rng=np.random.default_rng(20261216)
    x=PB[k].dropna().values; m=len(x); b=np.median(x[rng.integers(0,m,(10000,m))],axis=1); rows.append(dict(measure=k,n=m,median=np.median(x),ci_lo=np.quantile(b,.025),ci_hi=np.quantile(b,.975),q10=np.quantile(x,.1),q25=np.quantile(x,.25),q75=np.quantile(x,.75),q90=np.quantile(x,.9),share_positive=np.mean(x>0)))
pd.DataFrame(rows).to_csv('lookahead_bootstrap.csv',index=False)
# Spearman correlation of table_q95_gain with latitude (communities.csv): 0.46
# same-sample rows: the plants where the 100% table and perfect foresight are both in range
m=PB.table_q100_gain.notna()&PB.oracle_gain.notna()
for k in('table_q95_gain','table_q100_gain','oracle_gain'):
    rng=np.random.default_rng(20261216)
    x=PB.loc[m,k].values; n_=len(x); b=np.median(x[rng.integers(0,n_,(10000,n_))],axis=1); rows.append(dict(measure=k+'_common',n=n_,median=np.median(x),ci_lo=np.quantile(b,.025),ci_hi=np.quantile(b,.975),q10=np.quantile(x,.1),q25=np.quantile(x,.25),q75=np.quantile(x,.75),q90=np.quantile(x,.9),share_positive=np.mean(x>0)))
pd.DataFrame(rows).to_csv('lookahead_bootstrap.csv',index=False)
