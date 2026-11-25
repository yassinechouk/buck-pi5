"""Measurements on the board-level testbenches (run run.py first).

    python simulation/ngspice/analyze.py   -> prints the table, writes results.json
"""
import json, os
import numpy as np
from run import read_raw, BENCHES, OUT, HERE

OC_TRIP = 2.495 * 10 / 16.65      # U602B threshold from VREF (V on IAMP)
OVP_TRIP = 2.495 * 224 / 100      # VOUT that trips U602A


def win(d, a, b):
    t = d['time']
    return (t >= a) & (t <= b)


def mean_t(t, y):
    return np.trapezoid(y, t) / (t[-1] - t[0])


def switching(d, a, b):
    """Duty cycle, frequency and gate drive over [a, b] from the switch node."""
    m = win(d, a, b)
    t, sw = d['time'][m], d['v(sw)'][m]
    vin = d['v(vin)'][m]
    on = sw > 0.5 * vin
    edges = t[1:][np.diff(on.astype(int)) == 1]
    duty = np.trapezoid(on.astype(float), t) / (t[-1] - t[0])
    f = (len(edges) - 1) / (edges[-1] - edges[0]) if len(edges) > 2 else float('nan')
    vgs = (d['v(gate)'] - d['v(sw)'])[m]
    vboot = (d['v(n_c201_1)'] - d['v(sw)'])[m]
    full_on = sw > 0.95 * vin
    vgs_on = float(np.median(vgs[full_on])) if full_on.any() else float('nan')
    return dict(duty=duty, f_sw=f, vgs_on=vgs_on, vboot_min=float(vboot.min()), n_pulses=len(edges))


def power(d, a, b, b_):
    m = win(d, a, b)
    t = d['time'][m]
    pin = mean_t(t, b_['vin'] * -d['i(vbat)'][m]) - mean_t(t, 20e-3 * d['i(vbat)'][m] ** 2)
    pout = mean_t(t, d['v(vout)'][m] * d['i(vload)'][m])
    return pin, pout


def analyze_switching(b, d):
    t = d['time']
    T = t[-1]
    m = win(d, T - 50e-6, T)
    sw, boot, vin = d['v(sw)'][m], d['v(n_c201_1)'][m], d['v(vin)'][m]
    r = dict(name=b['name'], vin=b['vin'], notes=b['notes'])
    r['sw_max'] = float(sw.max())
    r['sw_min'] = float(sw.min())
    r['vin_max'] = float(vin.max())
    r['boot_max'] = float(boot.max())
    r['boot_minus_sw_min'] = float((boot - sw).min())
    tt = t[m]
    rise = np.where(np.diff((sw > 0.5 * vin).astype(int)) == 1)[0]
    if len(rise):
        k = rise[-1]
        seg = (tt > tt[k] - 20e-9) & (tt < tt[k] + 60e-9)
        x = sw[seg]
        r['sw_overshoot_V'] = float(x.max() - np.median(vin))
        r['sw_rise_10_90_ns'] = float(1e9 * (tt[seg][np.argmax(x > 0.9 * np.median(vin))] - tt[seg][np.argmax(x > 0.1 * np.median(vin))]))
    r.update(switching(d, T - 50e-6, T))
    return r


def analyze(b):
    d = read_raw(os.path.join(OUT, b['name'] + '.raw'))
    if b['name'].startswith('switching'):
        return analyze_switching(b, d)
    t = d['time']
    r = dict(name=b['name'], vin=b['vin'], notes=b['notes'])
    T = t[-1]
    vout = d['v(vout)']
    st = win(d, 0.3e-3, T)
    r['iamp_peak_after_0.3ms'] = float(d['v(iamp)'][st].max())
    r['oc_latched'] = bool(d['v(oc)'].max() > 2.5)
    r['ovp_latched'] = bool(d['v(ovp)'].max() > 2.5)
    r['fuse_open'] = bool(d['v(fuse_i2t)'].max() >= 26)
    m = win(d, 0, 2e-3)
    r['tri_min'] = float(d['v(tri)'][win(d, 1e-3, 2e-3)].min())
    r['tri_max'] = float(d['v(tri)'][win(d, 1e-3, 2e-3)].max())
    r['p5v'] = float(d['v(p5v)'][-1]) if not r['fuse_open'] else float('nan')
    r['vref'] = float(d['v(vref)'][win(d, 1e-3, 2e-3)].mean())
    if b['name'].startswith(('startup', 'dropout', 'light')):
        a = T - 1e-3
        mm = win(d, a, T)
        r['vout_mean'] = float(mean_t(t[mm], vout[mm]))
        r['vout_ripple_pp_mV'] = float(1e3 * (vout[mm].max() - vout[mm].min()))
        r['vout_overshoot'] = float(vout[win(d, 0.3e-3, T)].max())
        i95 = np.argmax(vout > 0.95 * r['vout_mean'])
        r['t_95_ms'] = float(t[i95] * 1e3)
        r.update(switching(d, a, T))
        pin, pout = power(d, a, T, b)
        r['pin_W'], r['pout_W'], r['efficiency'] = float(pin), float(pout), float(pout / pin)
        r['iL_peak_A'] = float(d['i(ll101)'][mm].max())
        r['vc_max'] = float(d['v(vc)'][st].max())
    if b['name'].startswith('step'):
        i0, i1, ton, toff = b['iload']
        r['vout_before'] = float(mean_t(t[win(d, ton - 1e-3, ton)], vout[win(d, ton - 1e-3, ton)]))
        r['dip_V'] = float(vout[win(d, ton, ton + 2e-3)].min())
        r['peak_V'] = float(vout[win(d, toff, toff + 2e-3)].max())
        r['iamp_peak_step'] = float(d['v(iamp)'][win(d, ton, toff)].max())
        r['vc_max_step'] = float(d['v(vc)'][win(d, ton, toff)].max())
        r.update({k + '_5A': v for k, v in switching(d, toff - 1e-3, toff).items()})
        if r['oc_latched']:
            r['t_oc_ms'] = float(t[np.argmax(d['v(oc)'] > 2.5)] * 1e3)
    if b['faults']:
        tf = float(b['faults'][0].split('@')[1].replace('m', 'e-3'))
        r['t_fault_ms'] = tf * 1e3
        aft = win(d, tf, T)
        r['vout_max_after_fault'] = float(vout[aft].max())
        r['iL_peak_after_fault'] = float(d['i(ll101)'][aft].max())
        if r['oc_latched']:
            r['t_oc_after_fault_us'] = float((t[np.argmax(d['v(oc)'] > 2.5)] - tf) * 1e6)
        if r['ovp_latched']:
            r['t_ovp_after_fault_us'] = float((t[np.argmax(d['v(ovp)'] > 2.5)] - tf) * 1e6)
    iscr = d['i(vq603_a)']
    r['scr_peak_A'] = float(iscr.max())
    if iscr.max() > 1:
        k = np.argmax(iscr > 1)
        r['t_scr_ms'] = float(t[k] * 1e3)
        seg = win(d, t[k], t[k] + 50e-6)
        di = np.diff(iscr[seg]) / np.diff(t[seg])
        r['scr_didt_A_per_us'] = float(np.max(di) / 1e6)
        r['scr_i2t_A2s'] = float(np.trapezoid(iscr[iscr > 0] ** 2, t[iscr > 0]))
    if r['fuse_open']:
        r['t_fuse_open_ms'] = float(t[np.argmax(d['v(fuse_i2t)'] >= 26)] * 1e3)
    r['fuse_i2t_A2s'] = float(d['v(fuse_i2t)'].max())
    r['vout_max'] = float(vout[st].max())
    r['vout_end'] = float(vout[-1])
    return r


if __name__ == '__main__':
    res = [analyze(b) for b in BENCHES if os.path.exists(os.path.join(OUT, b['name'] + '.raw'))]
    json.dump(res, open(os.path.join(HERE, 'results.json'), 'w'), indent=1)
    for r in res:
        print('\n' + r['name'], {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ('name',)})
