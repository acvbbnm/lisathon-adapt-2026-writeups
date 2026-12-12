import numpy as np, datetime
def load(path='data/fnew-2026-11.csv', t0='2026-11-16 16:58:00', t1='2026-11-16 17:02:00'):
    ts=[];fs=[]
    for line in open(path):
        if line.startswith('2026-11-16 16:5') or line.startswith('2026-11-16 17:0'):
            d,f=line.strip().split(',')
            if t0<=d<=t1:
                dt=datetime.datetime.strptime(d,'%Y-%m-%d %H:%M:%S').replace(tzinfo=datetime.UTC)
                ts.append(dt.timestamp()); fs.append(float(f))
    return np.array(ts), np.array(fs)

def windows(ts, fs, T0, mode='linear', N=60, n=64, dt=1e-4, shift=0.0):
    # phase integration: cycles(t) = integral f
    REF=1794848300.0; ts=ts-REF; T0=T0-REF
    grid = T0 + np.arange(0, 80, dt)
    if mode=='linear': f = np.interp(grid, ts+shift, fs)
    else:
        idx = np.searchsorted(ts+shift, grid, side='right')-1; f = fs[idx]
    cyc = np.concatenate([[0], np.cumsum(f[:-1]*dt)])
    bounds = np.interp(np.arange(0, N*n+1, N), cyc, grid)
    durs = np.diff(bounds)
    return 100*N/durs, bounds+REF
