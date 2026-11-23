"""Converts LTspice binary .raw files into compressed numpy .npz files.

The .raw files are not committed (too large); regenerate them by running the
testbenches in LTspice. .step runs are detected (time going back to 0) and
their start indices are stored under the "starts" key.

Usage: python raw2npz.py path/to/*.raw
"""
import numpy as np, sys, re
def read(p):
    b=open(p,'rb').read()
    i=b.find(b'B\x00i\x00n\x00a\x00r\x00y\x00:\x00\n\x00')
    hdr=b[:i].decode('utf-16-le'); data=b[i+len('Binary:\n')*2:]
    nv=int(re.search(r'No. Variables:\s*(\d+)',hdr).group(1))
    npts=int(re.search(r'No. Points:\s*(\d+)',hdr).group(1))
    names=[l.split('\t')[2] for l in hdr.split('Variables:\n')[1].strip('\n').split('\n')]
    dt=np.dtype([('t','<f8')]+[('v%d'%k,'<f4') for k in range(1,nv)])
    a=np.frombuffer(data[:npts*dt.itemsize],dtype=dt)
    out={'time':np.abs(a['t'])}
    for k in range(1,nv): out[names[k]]=a['v%d'%k]
    return out
for p in sys.argv[1:]:
    d=read(p); t=d['time']
    starts=[0]+list(np.where(np.diff(t)<0)[0]+1)
    np.savez_compressed(p.replace('.raw','.npz'),**{k:v.astype(np.float32) if k!='time' else v for k,v in d.items()},starts=np.array(starts))
    print(p,len(t),starts,list(d))
