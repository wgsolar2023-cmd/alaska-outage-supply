# Fetch NSRDB Polar v4.0.0 hourly GHI and DHI (public AWS copy, no API key) for the plants at or north of 60 N, 2014-2023.
import sys, os, time, numpy as np, pandas as pd, fsspec, h5py
from concurrent.futures import ProcessPoolExecutor
OUT=os.environ.get('MODEL_HOME',os.getcwd())+'/nsrdb'; BASE='https://nrel-pds-nsrdb.s3.amazonaws.com/polar/v4.0.0/nsrdb_polar_irradiance_{}.h5'
BASET='https://nrel-pds-nsrdb.s3.amazonaws.com/polar/v4.0.0/nsrdb_polar_pv_{}.h5'
def job(args):
    yr,items=args; f=None
    for attempt in range(4):
        try:
            fs=fsspec.filesystem('https'); f=fs.open(BASE.format(yr),'rb',block_size=2**21,cache_type='blockcache'); h=h5py.File(f,'r'); ht=h5py.File(fs.open(BASET.format(yr),'rb',block_size=2**21,cache_type='blockcache'),'r'); break
        except Exception as ex: time.sleep(5*(attempt+1))
    done=[]
    for c,gid in items:
        fn=f'{OUT}/{c.replace(" ","_")}_{yr}.npz'
        if os.path.exists(fn): done.append(c); continue
        for attempt in range(4):
            try:
                g=h['ghi'][:,gid]; d=h['dhi'][:,gid]; ta=ht['air_temperature'][:,gid]; ti=h['time_index'][:].astype(str)
                np.savez(fn,ghi=g,dhi=d,tair=ta,tscale=float(ht['air_temperature'].attrs.get('scale_factor',1.0)),time=ti,gid=gid); done.append(c); break
            except Exception as ex: time.sleep(5*(attempt+1))
    return yr,len(done)
if __name__=='__main__':
    S=pd.read_csv(OUT+'/sites.csv',index_col=0); items=[(c,int(g)) for c,g in S.gid.items()]
    tasks=[(yr,items[i::2]) for yr in range(2014,2024) for i in range(2)]
    t=time.time()
    with ProcessPoolExecutor(8) as ex:
        for yr,n in ex.map(job,tasks): print(yr,n,round(time.time()-t),flush=True)
