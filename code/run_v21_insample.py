# Daily load shape at two of the 59 plants against the model. Run after setup23.py, sens23.py, run_res_cells.py in the same session.
# Hourly generator output (kW, hour as printed, local time) transcribed from published design reports:
#   Kaktovik, 3 January 2012: D. Vaught, Kaktovik wind-diesel analysis, V3 Energy 2013, pp. 24-26 (engines 1 and 4; daily total 14,943 kWh)
#   Point Hope, 6 March 2013: D. Vaught, Point Hope wind-diesel conceptual design report, 2014, pp. 40-41 (engines 6-8; daily total 20,141 kWh)
KAK=[587,632,631,638,634,653,645,657,682,689,630,629,666,638,629,613,628,607,587,568,568,566,571,595]
PTH=[817,916,886,891,951,921,955,896,883,901,893,837,808,838,854,854,836,808,753,717,716,726,754,730]
assert sum(KAK)==14943 and sum(PTH)==20141
TL9=pd.DatetimeIndex(M.T)-pd.Timedelta(hours=9)                          # model hours in Alaska Standard Time
def day_check(c,day,rec,share=.25,eff=.949):
    i,pk,m,P,L,k=setup(c); j=np.flatnonzero(TL9.normalize()==pd.Timestamp(day)); assert len(j)==24
    rec=np.array(rec,float); mod=L[j]*rec.sum()/L[j].sum()             # model day of the same date, scaled to the recorded energy
    out=dict(community=c,day=day,record_kWh=rec.sum(),record_peak_over_mean=rec.max()/rec.mean(),record_peak_hour=int(rec.argmax()),
             model_peak_over_mean=mod.max()/mod.mean(),model_peak_hour=int(mod.argmax()),corr=np.corrcoef(rec,mod)[0,1],mean_kW_model_plant=m)
    for h in (2,4):                                                       # battery alone from 90% of h hours of the plant's mean load
        E=.9*h*m*eff
        for n in (4,8,12,24):
            for tag,x in (('record',rec),('model',mod)):
                w=np.array([x[s:s+n].sum()*share for s in range(25-n)]); out[f'{tag}_{h}h_storage_{n}h_carried']=f'{int((w<=E).sum())}/{len(w)}'
    return out
pd.DataFrame([day_check('Kaktovik','2012-01-03',KAK),day_check('Point Hope','2013-03-06',PTH)]).to_csv('insample_days.csv',index=False)
