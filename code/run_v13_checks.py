# (A) Mountain Village water and sewer billing meters against station output; (B) within-hour variation of village load at Chevak.
# Stand-alone (pandas, numpy). Inputs in DATA (default ./data):
#   mv_station.csv   15-minute station totalizer of Mountain Village (columns GMT, kWh; GMT label at interval end), from MtVillageTotalizer.xlsx, MiGRIDS commit 8c0f692
#   chevak_201612.csv  ChevakDispatch201612.CSV, MiGRIDS commit 4bb0ed4 (columns DATE, TIME, Village Load, ...)
# Billing readings (cumulative kWh at the stamps printed in the audits, taken as GMT) are transcribed below from Appendix A of the two ANTHC audits:
# upper pump house, #2 well house (audit 1, PDF p. 30); middle pump house, cannery well house (audit 2, p. 32); lift stations 1 and 2 (audit 2, p. 33).
import os, io, numpy as np, pandas as pd
DATA=os.environ.get('MODEL_DATA','data'); MEAN_KW=316.2          # mean load of the twelve calendar months (run_v12_measured.py)
READ="""stamp,upper,well2,middle,cannery,lift1,lift2
2016-05-31 08:00,250888,9449,139334,155227,4791,111174
2016-06-30 08:00,254821,10323,140842,157988,5197,111537
2016-07-31 08:00,258440,10832,142226,160564,5532,111869
2016-08-31 08:00,262122,12261,143744,163162,5849,112368
2016-10-01 08:00,266052,13210,145333,165592,6372,112818
2016-10-31 08:00,270090,14907,146864,167945,7335,113459
2016-11-30 09:00,274338,18543,148401,170408,8502,114109
2017-01-01 09:00,278924,22909,150113,173688,10173,114792
2017-01-31 09:00,283076,26731,151722,177997,11679,115510
2017-02-28 09:00,287884,30037,153461,184384,13103,116134
2017-03-29 08:00,292953,33487,155326,191014,14419,116763
"""
rd=pd.read_csv(io.StringIO(READ),parse_dates=['stamp']).set_index('stamp')
st=pd.read_csv(DATA+'/mv_station.csv',parse_dates=['GMT']).set_index('GMT').kWh; rows=[]
for a,b in zip(rd.index[:-1],rd.index[1:]):
    tot=st[(st.index>a)&(st.index<=b)]; d=rd.loc[b]-rd.loc[a]; h=(b-a).total_seconds()/3600; assert len(tot)==4*h
    rows.append(dict(start=a,end=b,hours=h,station_kwh=tot.sum(),**d.to_dict(),four_kwh=d[['upper','well2','middle','cannery']].sum(),six_kwh=d.sum()))
Wm=pd.DataFrame(rows); Wm['four_pct']=100*Wm.four_kwh/Wm.station_kwh; Wm['six_pct']=100*Wm.six_kwh/Wm.station_kwh; Wm['six_kw']=Wm.six_kwh/Wm.hours
Wm.to_csv('mountain_village_water_meters.csv',index=False)
dj=Wm[(Wm.start>='2016-11-30')&(Wm.end<='2017-02-28 09:00')]
for k in('four','six'):
    kw=dj[k+'_kwh'].sum()/dj.hours.sum()
    print(k,'kWh',Wm[k+'_kwh'].sum(),'share %.2f%%'%(100*Wm[k+'_kwh'].sum()/Wm.station_kwh.sum()),'single periods %.1f-%.1f%%'%(Wm[k+'_pct'].min(),Wm[k+'_pct'].max()),
          'Dec-Feb %.2f%%'%(100*dj[k+'_kwh'].sum()/dj.station_kwh.sum()),'mean %.1f kW'%kw,'hours from a 90%% reserve: %.1f (2 h), %.1f (4 h)'%tuple(.9*hh*MEAN_KW*.949/kw for hh in(2,4)))
# B
c=pd.read_csv(DATA+'/chevak_201612.csv',usecols=[0,1,2],names=['d','t','village'],header=None,skiprows=0,dtype=str,encoding_errors='replace')
c=c[c.d.str.match(r'\d+/\d+/\d+',na=False)]; c['ts']=pd.to_datetime(c.d+' '+c.t,errors='coerce'); c['village']=pd.to_numeric(c.village,errors='coerce'); c=c.dropna().drop_duplicates('ts').set_index('ts').sort_index()
c=c[(c.index>=pd.Timestamp('2016-12-08 13:00'))&(c.index<pd.Timestamp('2016-12-11 13:00'))]; v=c.village
s=v.resample('1s').ffill(); h=s.resample('1h').mean(); q=s.resample('15min').mean(); g=v.index.floor('h')
out=pd.DataFrame({'hour_mean_kw':h,'max_reading_over_mean':v.groupby(g).max()/h,'max_15min_over_mean':q.groupby(q.index.floor('h')).max()/h,'min_reading_over_mean':v.groupby(g).min()/h})
out.to_csv('chevak_within_hour.csv'); r=out.max_reading_over_mean
print('Chevak readings',len(v),'hours',len(h),'highest reading over hourly mean: median %.3f, max %.3f; 15-min: median %.3f, max %.3f'%(r.median(),r.max(),out.max_15min_over_mean.median(),out.max_15min_over_mean.max()))
