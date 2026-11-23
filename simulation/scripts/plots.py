import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
"""Generates the README figures from the .npz files (see raw2npz.py).

Usage (from the repo root):
    python simulation/scripts/raw2npz.py simulation/ltspice/*.raw
    python simulation/scripts/plots.py
"""
import os
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
res=os.path.join(ROOT,'simulation','ltspice'); out=os.path.join(ROOT,'images'); os.makedirs(out,exist_ok=True)
BLUE,ORANGE,AQUA,YEL,MAG,GRN,VIO,RED='#2a78d6','#eb6834','#1baf7a','#eda100','#e87ba4','#008300','#6250d6','#e34948'
INK,INK2,MUTED,GRID,AXIS,SURF='#0b0b0b','#52514e','#898781','#e1e0d9','#c3c2b7','#fcfcfb'
plt.rcParams.update({'figure.facecolor':'white','axes.facecolor':SURF,'axes.edgecolor':AXIS,'axes.labelcolor':INK2,
 'xtick.color':MUTED,'ytick.color':MUTED,'axes.grid':True,'grid.color':GRID,'grid.linewidth':0.6,'font.size':10,
 'axes.spines.top':False,'axes.spines.right':False,'lines.linewidth':1.4,'axes.titlesize':10.5,'axes.titleweight':'bold','axes.titlecolor':INK,'axes.titlelocation':'left'})
def runs(f):
    d=np.load(f'{res}/{f}.npz'); s=list(d['starts'])+[len(d['time'])]
    return [{k:d[k][s[i]:s[i+1]] for k in d.files if k!='starts'} for i in range(len(s)-1)]
def env(t,y,a,b,n=3000):
    m=(t>=a)&(t<=b); t=t[m]; y=y[m]
    if len(t)<=2*n: return t,y
    edges=np.linspace(a,b,n+1); idx=np.searchsorted(t,edges)
    T=[];Y=[]
    for i in range(n):
        s,e=idx[i],idx[i+1]
        if e<=s: continue
        seg=y[s:e]; i1,i2=np.argmin(seg),np.argmax(seg)
        for j in sorted((i1,i2)): T.append(t[s+j]); Y.append(seg[j])
    return np.array(T),np.array(Y)
def line(ax,r,k,a,b,c,lab=None,scale=1e3,**kw):
    t,y=env(r['time'],r[k],a,b); ax.plot(t*scale,y,color=c,label=lab,**kw)
def band(ax,r,k,a,b,c,lab=None,n=600,lo_on=True):
    t=r['time']; y=r[k]; m=(t>=a)&(t<=b); t=t[m]; y=y[m]
    e=np.linspace(a,b,n+1); idx=np.searchsorted(t,e); tc=[];lo=[];hi=[]
    for i in range(n):
        s_,e_=idx[i],idx[i+1]
        if e_<=s_: continue
        tc.append((e[i]+e[i+1])/2); lo.append(y[s_:e_].min()); hi.append(y[s_:e_].max())
    tc=np.array(tc)*1e3
    ax.plot(tc,hi,color=c,label=lab); (ax.plot(tc,lo,color=c,lw=1,ls='-',alpha=0.55) if lo_on else None)
def hline(ax,y,txt):
    ax.axhline(y,color=MUTED,ls='--',lw=1); ax.annotate(txt,(1,y),xycoords=('axes fraction','data'),xytext=(-4,3),textcoords='offset points',ha='right',va='bottom',color=INK2,fontsize=8.5)
def vline(axs,x,txt):
    for i,ax in enumerate(axs):
        ax.axvline(x,color=INK2,lw=0.8,ls=':')
    axs[0].annotate(txt,(x,1),xycoords=('data','axes fraction'),xytext=(3,-12),textcoords='offset points',color=INK2,fontsize=8.5)
def save(fig,name,title):
    fig.suptitle(title,x=0.01,ha='left',fontsize=12.5,fontweight='bold',color=INK); fig.tight_layout(); fig.savefig(f'{out}/{name}.png',dpi=150); plt.close(fig); print('saved',name)
T0=50e-6
# 1 normal
r=runs('tb_normal')[0]
fig,axs=plt.subplots(1,2,figsize=(11,3.8),gridspec_kw={'width_ratios':[2,1]})
line(axs[0],r,'V(vout)',T0,30e-3,BLUE); axs[0].set_xlabel('time (ms)'); axs[0].set_ylabel('V(vout) (V)')
axs[0].set_title('Soft-start, then 0.5 → 2.5 A step at 20 ms'); hline(axs[0],5.17,'5.17 V')
t=r['time']; m=(t>15e-3)&(t<15.05e-3)
axs[1].plot((t[m]-15e-3)*1e6,r['V(vout)'][m]*1e3-5000,color=BLUE); axs[1].set_xlabel('time (µs)'); axs[1].set_ylabel('V(vout) − 5 V (mV)')
w=r['V(vout)'][(t>15e-3)&(t<20e-3)]; axs[1].set_title(f'Ripple: {1e3*(w.max()-w.min()):.1f} mV p-p (zoom at 15 ms)')
save(fig,'tb_normal','Nominal operation — Vin = 25 V, 10 Ω load')
# 2 full load
rr=runs('tb_full_load'); fig,axs=plt.subplots(3,1,figsize=(10,7.5),sharex=True)
for r,c,l in zip(rr,[BLUE,ORANGE],['Vin = 7 V','Vin = 25 V']):
    line(axs[0],r,'V(vout)',T0,30e-3,c,l); band(axs[1],r,'I(L1)',T0,30e-3,c,l); band(axs[2],r,'V(iamp)',T0,30e-3,c,l,lo_on=False)
axs[0].set_ylabel('V(vout) (V)'); axs[0].set_title('Output voltage'); axs[0].legend(frameon=False,loc='lower right')
axs[1].set_ylabel('I(L1) (A)'); axs[1].set_title('Inductor current — upper / lower peak envelope')
axs[2].set_ylabel('V(iamp) (V)'); axs[2].set_title('Current image V(iamp), peak — stays below the current-limit threshold'); hline(axs[2],1.50,'threshold 1.50 V (7.5 A)')
axs[2].set_xlabel('time (ms)')
save(fig,'tb_full_load','Full load 5 A (1 Ω) — Vin = 7 V and 25 V')
# 3 load step
rr=runs('tb_load_step'); fig,axs=plt.subplots(2,2,figsize=(11,6.5),sharey='row')
for j,(a,b,tt) in enumerate([(19.5e-3,22e-3,'Step up 0.5 → 5 A (20 ms)'),(24.5e-3,27e-3,'Step down 5 → 0.5 A (25 ms)')]):
    for r,c,l in zip(rr,[BLUE,ORANGE],['Vin = 7 V','Vin = 25 V']):
        line(axs[0,j],r,'V(vout)',a,b,c,l); band(axs[1,j],r,'V(iamp)',a,b,c,l,n=250,lo_on=False)
    axs[0,j].set_title(tt); axs[1,j].set_xlabel('time (ms)'); hline(axs[1,j],1.50,'threshold 1.50 V')
axs[0,0].set_ylabel('V(vout) (V)'); axs[1,0].set_ylabel('V(iamp) (V)'); axs[0,0].legend(frameon=False)
s=[]
for r,l in zip(rr,['7 V','25 V']):
    t=r['time']; w=r['V(vout)'][(t>19e-3)]; s.append(f'{l}: {w.min():.2f} … {w.max():.2f} V')
axs[0,1].annotate('\n'.join(s),(0.98,0.95),xycoords='axes fraction',ha='right',va='top',fontsize=8.5,color=INK2)
save(fig,'tb_load_step','Load step 0.5 ↔ 5 A — current limit does not trip')
# 4 output short
r=runs('tb_output_short')[0]; fig,axs=plt.subplots(3,1,figsize=(10,7),sharex=True); a,b=14.8e-3,16e-3
line(axs[0],r,'V(vout)',a,b,BLUE); axs[0].set_ylabel('V(vout) (V)'); axs[0].set_title('Output voltage')
line(axs[1],r,'I(L1)',a,b,ORANGE); axs[1].set_ylabel('I(L1) (A)'); axs[1].set_title('Inductor current — 8.8 A peak, then cut off (~80 µs)')
line(axs[2],r,'V(oc)',a,b,AQUA); axs[2].set_ylabel('V(oc) (V)'); axs[2].set_title('Overcurrent latch (oc) — stays high'); axs[2].set_xlabel('time (ms)')
vline(axs,15,'0.1 Ω short')
save(fig,'tb_output_short','Output short at 15 ms — current limit latches, fuse intact')
# 5 m1 short
r=runs('tb_m1_short')[0]; fig,axs=plt.subplots(4,1,figsize=(10,9),sharex=True); a,b=11.95e-3,12.4e-3
line(axs[0],r,'V(vout)',a,b,BLUE); axs[0].set_ylabel('V(vout) (V)'); axs[0].set_title('Output voltage — clamped by the crowbar'); hline(axs[0],5.6,'OVP threshold 5.6 V')
line(axs[1],r,'V(ovp)',a,b,VIO); axs[1].set_ylabel('V(ovp) (V)'); axs[1].set_title('OVP signal (latch, then SCR firing)')
line(axs[2],r,'Ic(Q2)',a,b,RED); axs[2].set_ylabel('Ic(Q2) (A)'); axs[2].set_title(f"Crowbar current (peak {np.abs(r['Ic(Q2)'][r['time']>T0]).max():.0f} A)")
line(axs[3],r,'I(S1)',a,b,ORANGE); axs[3].set_ylabel('I(S1) (A)'); axs[3].set_title('Fuse current — fuse opens'); axs[3].set_xlabel('time (ms)')
vline(axs,12,'M1 shorted')
save(fig,'tb_m1_short','Fault: MOSFET M1 shorted at 12 ms — Vin = 25 V')
# 6 vref fault
r=runs('tb_fault_vref')[0]; fig,axs=plt.subplots(3,1,figsize=(10,7),sharex=True); a,b=T0,20e-3
line(axs[0],r,'V(vout)',a,b,BLUE); axs[0].set_ylabel('V(vout) (V)'); axs[0].set_title('Output voltage'); hline(axs[0],5.6,'OVP threshold 5.6 V')
line(axs[1],r,'V(ovp)',a,b,VIO); axs[1].set_ylabel('V(ovp) (V)'); axs[1].set_title('OVP signal')
line(axs[2],r,'Ic(Q2)',a,b,RED); axs[2].set_ylabel('Ic(Q2) (A)'); axs[2].set_title('Crowbar current'); axs[2].set_xlabel('time (ms)')
save(fig,'tb_fault_vref','Fault: drifted reference (vref = 3 V instead of 2.5 V)')
