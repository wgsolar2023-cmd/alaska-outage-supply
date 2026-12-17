# Winter load of a metered clinic (Tazlina CRNA clinic, ANTHC BMON building 170, cumulative kWh sensor of the building's electricity meter).
# Stand-alone. Input: the readings of that sensor from 1 January 2025 to 15 December 2026 (UTC), as returned in JSON by the readings interface of https://anthc.bmon.org,
# saved as pulseAbs_raw.json in BMON_DIR (default ./bmon). Not redistributed; writes derived statistics only.
import os, json, numpy as np, pandas as pd
V=os.environ.get('BMON_DIR','bmon'); d=json.load(open(V+'/pulseAbs_raw.json'))['data']
r=pd.DataFrame(d['readings'],columns=['t','kwh']); r['t']=pd.to_datetime(r.t,utc=True).dt.tz_convert('US/Alaska'); r=r[(r.t>='2025-11-30')&(r.t<'2026-03-02')]
h=pd.date_range('2025-12-01','2026-03-01',freq='h',tz='US/Alaska'); ts=lambda x: np.array([v.timestamp() for v in x])
hk=np.diff(np.interp(ts(h),ts(r.t),r.kwh.values))                     # hourly energy, register interpolated to the hour
rows=[dict(window_h=n,mean_kW=hk.mean(),p95_kWh=(s:=pd.Series(hk).rolling(n).sum().dropna()).quantile(.95),max_kWh=s.max(),
           battery_kWh_from_90pct=s.quantile(.95)/(.9*.949),max_reading_gap_s=np.diff(ts(r.t)).max()) for n in (4,8,24,72)]
pd.DataFrame(rows).to_csv('clinic_winter.csv',index=False); print(pd.DataFrame(rows).round(1).to_string())
