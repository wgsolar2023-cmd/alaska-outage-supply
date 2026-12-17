# Export a MiGRIDS totalizer workbook (ACEP, commit 8c0f692, MIT licence) to the 15-minute csv read by run_v12_measured.py.
# Usage: python export_totalizer.py <workbook.xlsx> <sheet> <out.csv> [first GMT] [last GMT]
# Reads the load-profile sheet (GMT date and time at interval end, kWh in the interval, event code, direction), drops repeated times,
# drops every time that appears more than once (the workbook repeats some intervals with different values), sorts by time and keeps
# the longest run of consecutive 15-minute intervals; run_v12_measured.py requires an unbroken series.
import sys, datetime as dt, openpyxl, pandas as pd, numpy as np
f,sheet,out=sys.argv[1:4]; ws=openpyxl.load_workbook(f,read_only=True)[sheet]; rows=[]
for i,r in enumerate(ws.iter_rows(values_only=True),start=1):
    if r and isinstance(r[0],(int,float)) and len(r)>5 and isinstance(r[2],dt.datetime) and isinstance(r[3],dt.time):
        rows.append(dict(GMT=dt.datetime.combine(r[2].date(),r[3]),row=i,meter=int(r[0]),kWh=float(r[1]),event=int(r[4] or 0),direction=r[5]))
d=pd.DataFrame(rows).drop_duplicates('GMT',keep=False).sort_values('GMT').reset_index(drop=True)
brk=np.r_[0,np.flatnonzero(d.GMT.diff().ne(pd.Timedelta(minutes=15)).values[1:])+1,len(d)]; k=np.argmax(np.diff(brk))
d=d.iloc[brk[k]:brk[k+1]]
if len(sys.argv)>5: d=d[(d.GMT>=pd.Timestamp(sys.argv[4]))&(d.GMT<=pd.Timestamp(sys.argv[5]))]
d.to_csv(out,index=False); print(out,len(d),d.GMT.min(),d.GMT.max())
# Used in the manuscript:
#   python export_totalizer.py MtVillageTotalizer.xlsx 'Mt Village LP Data' mv_station.csv '2016-05-31 08:15' '2017-12-31 09:00'
#   python export_totalizer.py StMaryTotalizer.xlsx "StMary's LP Data" sm_station.csv
