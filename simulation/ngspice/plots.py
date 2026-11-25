"""Figures for docs/09_board_simulation.md (run run.py first).

    python simulation/ngspice/plots.py   -> images/hw_*.png
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from run import read_raw, OUT, HERE

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
IMG = os.path.join(ROOT, 'images')
BLUE, ORANGE, AQUA, YEL, MAG, GRN, VIO, RED = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948'
INK, INK2, MUTED, GRID, AXIS, SURF = '#0b0b0b', '#52514e', '#898781', '#e1e0d9', '#c3c2b7', '#fcfcfb'
plt.rcParams.update({'figure.facecolor': 'white', 'axes.facecolor': SURF, 'axes.edgecolor': AXIS, 'axes.labelcolor': INK2,
                     'xtick.color': MUTED, 'ytick.color': MUTED, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.6,
                     'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'lines.linewidth': 1.4,
                     'axes.titlesize': 10.5, 'axes.titleweight': 'bold', 'axes.titlecolor': INK, 'axes.titlelocation': 'left'})
RES = {r['name']: r for r in json.load(open(os.path.join(HERE, 'results.json')))}


def load(name):
    return read_raw(os.path.join(OUT, name + '.raw'))


def env(t, y, a, b, n=2500):
    """min/max envelope so that switching ripple survives the decimation"""
    m = (t >= a) & (t <= b)
    t, y = t[m], y[m]
    if len(t) <= 2 * n:
        return t, y
    idx = np.searchsorted(t, np.linspace(a, b, n + 1))
    T, Y = [], []
    for i in range(n):
        s, e = idx[i], idx[i + 1]
        if e <= s:
            continue
        seg = y[s:e]
        for j in sorted((np.argmin(seg), np.argmax(seg))):
            T.append(t[s + j]); Y.append(seg[j])
    return np.array(T), np.array(Y)


def plot(ax, d, k, a, b, c, lab=None, scale=1e3, off=0.0, mul=1.0, **kw):
    t, y = env(d['time'], d[k], a, b)
    ax.plot((t - off) * scale, y * mul, color=c, label=lab, **kw)


def hline(ax, y, txt, c=MUTED):
    ax.axhline(y, color=c, ls='--', lw=1)
    ax.annotate(txt, (1, y), xycoords=('axes fraction', 'data'), xytext=(-4, 3), textcoords='offset points',
                ha='right', va='bottom', color=INK2, fontsize=8.5)


def save(fig, name, title):
    fig.suptitle(title, x=0.01, ha='left', fontsize=12.5, fontweight='bold', color=INK)
    fig.tight_layout()
    fig.savefig(os.path.join(IMG, name + '.png'), dpi=150)
    plt.close(fig)
    print('saved', name)


# 1. start-up at full load, three battery voltages + steady-state waveforms
fig, axs = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw={'width_ratios': [1.4, 1]})
for n, c in (('startup_7v', ORANGE), ('startup_12v', AQUA), ('startup_26v', BLUE)):
    d = load(n); r = RES[n]
    plot(axs[0], d, 'v(vout)', 0, 14e-3, c, f'{r["vin"]:.0f} V in: {r["vout_mean"]:.3f} V, η = {100 * r["efficiency"]:.1f} %')
axs[0].set_xlabel('time (ms)'); axs[0].set_ylabel('V(VOUT) (V)'); axs[0].legend(loc='lower right', fontsize=8.5, frameon=False)
axs[0].set_title('Soft-start into a 1.03 Ω load (5 A)')
d = load('startup_7v'); t = d['time']; a = t[-1] - 20e-6; b = t[-1]
plot(axs[1], d, 'v(tri)', a, b, MUTED, 'TRI (U301B)', scale=1e6, off=a)
plot(axs[1], d, 'v(vc)', a, b, ORANGE, 'VC', scale=1e6, off=a)
t2, y = env(t, d['v(gate)'] - d['v(sw)'], a, b)
axs[1].plot((t2 - a) * 1e6, y, color=BLUE, label='V_GS Q101')
axs[1].set_xlabel('time (µs)'); axs[1].set_ylabel('V'); axs[1].legend(loc='lower left', fontsize=8.5, frameon=False, ncol=3)
r = RES['startup_7v']
axs[1].set_title(f'7 V, 5 A: duty {100 * r["duty"]:.0f} %, {r["f_sw"] / 1e3:.1f} kHz, V_GS {r["vgs_on"]:.2f} V')
axs[1].set_ylim(-0.5, 5.8)
save(fig, 'hw_startup', 'Board netlist — start-up and steady state (TPS28225, real oscillator, TL431)')

# 2. load steps
fig, axs = plt.subplots(2, 2, figsize=(11.5, 5.6), sharex=True)
for j, n in enumerate(('step_7v', 'step_26v')):
    d = load(n); r = RES[n]
    plot(axs[0, j], d, 'v(vout)', 13.5e-3, 22e-3, BLUE)
    hline(axs[0, j], 4.75, '4.75 V (Pi 5 −5 %)'); hline(axs[0, j], 5.59, 'OVP 5.59 V', RED)
    axs[0, j].set_ylim(4.6, 5.7); axs[0, j].set_ylabel('V(VOUT) (V)')
    axs[0, j].set_title(f'{r["vin"]:.0f} V in: dip {r["dip_V"]:.3f} V, peak {r["peak_V"]:.3f} V')
    plot(axs[1, j], d, 'v(iamp)', 13.5e-3, 22e-3, ORANGE)
    hline(axs[1, j], float(np.mean(d['v(n_r611_2)'][-100:])), 'current-limit threshold', RED)
    axs[1, j].set_ylabel('V(IAMP) (V)'); axs[1, j].set_xlabel('time (ms)')
    axs[1, j].set_title(f'IAMP peak {r["iamp_peak_step"]:.3f} V (0.20 V/A)')
save(fig, 'hw_load_step', 'Board netlist — 0.5 → 5 → 0.5 A load steps')

# 3. faults
fig, axs = plt.subplots(1, 3, figsize=(13, 3.9))
d = load('output_short'); r = RES['output_short']
plot(axs[0], d, 'i(ll101)', 11.98e-3, 12.06e-3, BLUE, 'I(L101)', scale=1e6, off=12e-3)
plot(axs[0], d, 'v(oc)', 11.98e-3, 12.06e-3, RED, 'OC latch (V)', scale=1e6, off=12e-3)
axs[0].set_xlabel('time after the short (µs)'); axs[0].legend(fontsize=8.5, frameon=False)
axs[0].set_title(f'Output short: latched in {r["t_oc_after_fault_us"]:.1f} µs, {r["iL_peak_after_fault"]:.1f} A peak')
d = load('m1_short'); r = RES['m1_short']
plot(axs[1], d, 'v(vout)', 11.95e-3, 13e-3, BLUE, 'V(VOUT) (V)', off=12e-3)
ax2 = axs[1].twinx(); ax2.spines['right'].set_visible(True)
plot(ax2, d, 'i(vq603_a)', 11.95e-3, 13e-3, ORANGE, 'I SCR (A)', off=12e-3)
ax2.set_ylabel('SCR current (A)', color=ORANGE)
axs[1].set_xlabel('time after the fault (ms)'); axs[1].set_ylabel('V(VOUT) (V)', color=BLUE)
axs[1].set_title(f'Q101 shorted: {r["vout_max_after_fault"]:.2f} V max, fuse open at +{r["t_fuse_open_ms"] - 12:.2f} ms')
d = load('fault_vref'); r = RES['fault_vref']
plot(axs[2], d, 'v(vout)', 0, 14e-3, BLUE, 'V(VOUT)')
plot(axs[2], d, 'v(ovp)', 0, 14e-3, RED, 'OVP latch')
hline(axs[2], 5.59, 'OVP 5.59 V', RED)
axs[2].set_xlabel('time (ms)'); axs[2].legend(fontsize=8.5, frameon=False, loc='center left')
axs[2].set_title(f'U303 at 3.0 V: {r["vout_max"]:.2f} V max, then latched off')
save(fig, 'hw_faults', 'Board netlist — fault cases at 26 V')

# 4. switch node
d = load('switching_26v'); r = RES['switching_26v']; t = d['time']
k = np.where(np.diff((d['v(sw)'] > 13).astype(int)) == 1)[0][-2]
t0 = t[k]
fig, axs = plt.subplots(1, 2, figsize=(11.5, 3.6))
for ax, (a, b) in zip(axs, ((t0 - 30e-9, t0 + 120e-9), (t0 - 0.5e-6, t0 + 10.5e-6))):
    sc = 1e9 if b - a < 1e-6 else 1e6
    plot(ax, d, 'v(sw)', a, b, BLUE, 'SW', scale=sc, off=t0)
    plot(ax, d, 'v(n_c201_1)', a, b, ORANGE, 'BOOT', scale=sc, off=t0)
    hline(ax, 33, 'BOOT abs. max 33 V', RED)
    ax.set_xlabel('time (ns)' if sc == 1e9 else 'time (µs)'); ax.set_ylabel('V')
axs[0].legend(fontsize=8.5, frameon=False, loc='center right')
axs[0].set_title(f'Turn-on edge: SW {r["sw_max"]:.1f} V max, BOOT {r["boot_max"]:.1f} V max')
axs[1].set_title('One period')
save(fig, 'hw_switching', 'Board netlist — switch node at 26 V, 5 A, 3 nH hot loop')
