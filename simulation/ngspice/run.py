"""Board-level testbenches for the KiCad circuit (ngspice 42+).

    python simulation/ngspice/run.py            # all testbenches
    python simulation/ngspice/run.py startup_7v # one testbench

Each testbench = board.cir (generated from the KiCad netlist) + battery,
fuse (I2t), load and, for the fault cases, the injected defect.
Results: simulation/ngspice/results.json, raw data in simulation/ngspice/out/
(not committed), figures in images/hw_*.png (plots.py).
"""
import json, os, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
sys.path.insert(0, HERE)
import build_netlist  # noqa: E402

def bench(name, vin, t_end, load='r', rload=1.034, iload=None, faults=(), vref_u303=2.495,
          t_ramp=100e-6, tmax='10n', notes='', overrides=None, hot_loop_nh=0, save=None):
    return dict(name=name, vin=vin, t_end=t_end, load=load, rload=rload, iload=iload,
                faults=list(faults), vref_u303=vref_u303, t_ramp=t_ramp, tmax=tmax, notes=notes,
                overrides=overrides or {}, hot_loop_nh=hot_loop_nh, save=save)


# Load = R from VOUT to GND (rload) or a current step (iload = (i0, i1, t_on, t_off)).
BENCHES = [
    bench('startup_7v', 7.0, 14e-3, rload=1.034, notes='2S empty, 5 A: start-up and steady state'),
    bench('startup_12v', 12.0, 14e-3, rload=1.034, notes='3S nominal, 5 A'),
    bench('startup_26v', 26.0, 14e-3, rload=1.034, notes='6S full, 5 A'),
    bench('dropout_6v', 6.0, 14e-3, rload=1.034, notes='below the 2S minimum: duty clamp active'),
    bench('light_26v', 26.0, 14e-3, rload=51.7, notes='0.1 A (Pi idle, DCM): bootstrap refresh'),
    bench('step_7v', 7.0, 22e-3, load='i', iload=(0.5, 5.0, 14e-3, 18e-3), rload=1e6, notes='0.5 -> 5 -> 0.5 A'),
    bench('step_26v', 26.0, 22e-3, load='i', iload=(0.5, 5.0, 14e-3, 18e-3), rload=1e6, notes='0.5 -> 5 -> 0.5 A'),
    bench('output_short', 26.0, 14e-3, rload=10.34, faults=['out_short@12m'], notes='0.1 Ohm on VOUT at 12 ms'),
    bench('m1_short', 26.0, 13e-3, rload=10.34, faults=['m1_short@12m'], notes='Q101 drain-source short at 12 ms'),
    bench('fault_vref', 26.0, 14e-3, rload=10.34, vref_u303=3.0, notes='U303 reference at 3.0 V instead of 2.495 V'),
    bench('switching_26v', 26.0, 7.0e-3, rload=1.034, hot_loop_nh=3.0, tmax='2n',
          notes='5 A, 3 nH hot-loop inductance, 2 ns steps: switch-node edges and BOOT voltage',
          save=['v(vout)', 'v(vin)', 'v(sw)', 'v(gate)', 'v(n_c201_1)', 'v(pwm)', 'i(ll101)', 'i(vload)', 'i(vbat)']),
]


def board_file(b):
    if not b.get('overrides') and not b.get('hot_loop_nh'):
        return os.path.join(HERE, 'board.cir')
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, b['name'] + '_board.cir')
    build_netlist.build(path, hot_loop_nh=b.get('hot_loop_nh', 0), overrides=b['overrides'])
    return path


def netlist(b):
    t_end = b['t_end']
    lines = [f'* testbench {b["name"]}: {b["notes"]}',
             f'.include {os.path.join(HERE, "models", "parts.lib")}',
             f'.param vref_u303={b["vref_u303"]} vref_u603=2.495',
             f'.include {board_file(b)}',
             '* battery: source + 20 mOhm internal + 150 nH of cable, ramped in like a hot-plug',
             f'Vbat bat_p vin_rtn PWL(0 0 {b["t_ramp"]} {b["vin"]})',
             'Rbat bat_p bat_x 20m', 'Lbat bat_x bat_y 150n',
             # fuse F401 (Littelfuse 0453010): 5.6 mOhm cold, opens once I2t reaches its melting I2t (26 A2s)
             'Rxt60 bat_y n_f401_1 0.1m',
             'Vfuse n_f401_1 fuse_a 0',
             'Sfuse fuse_a n_f401_2 fuse_ok 0 FUSESW',
             '.model FUSESW SW(Ron=5.6m Roff=10Meg Vt=0.5 Vh=0.1)',
             'Bi2t 0 fuse_i2t I=i(Vfuse)*i(Vfuse)', 'Ci2t fuse_i2t 0 1 ic=0', 'Ri2t fuse_i2t 0 1e12',
             'Bok fuse_ok 0 V=v(fuse_i2t) < 26 ? 1 : 0',
             ]
    if b['load'] == 'r':
        lines.append(f'Vload vout load_n 0')
        lines.append(f'Rload load_n 0 {b["rload"]}')
    else:
        i0, i1, ton, toff = b['iload']
        lines.append(f'Vload vout load_n 0')
        lines.append(f'Iload load_n 0 PWL(0 0 2m {i0} {ton} {i0} {ton + 10e-6} {i1} {toff} {i1} {toff + 10e-6} {i0})')
        lines.append(f'Rload load_n 0 {b["rload"]}')
    for f in b['faults']:
        kind, t = f.split('@')
        tt = t.replace('m', 'e-3')
        if kind == 'out_short':
            lines += [f'Sshort vout 0 sc_ctl 0 SHORTSW', f'Vsc sc_ctl 0 PWL(0 0 {tt} 0 {float(tt) + 10e-9} 1)',
                      '.model SHORTSW SW(Ron=0.1 Roff=1G Vt=0.5 Vh=0.1)']
        if kind == 'm1_short':
            lines += [f'Sm1 vin sw m1_ctl 0 M1SW', f'Vm1 m1_ctl 0 PWL(0 0 {tt} 0 {float(tt) + 10e-9} 1)',
                      '.model M1SW SW(Ron=10m Roff=1G Vt=0.5 Vh=0.1)']
    lines += [f'.options method={b.get("method", "gear")} reltol=2e-3 abstol=10n vntol=50u itl4=200 rshunt=1e10',
              '.save time ' + ' '.join(b.get('save') or SAVE_NETS),
              f'.tran 10n {t_end} 0 {b["tmax"]} uic',
              '.control', 'set filetype=binary', 'run',
              'write ' + os.path.join(OUT, b['name'] + '.raw') + ' ' + ' '.join(b.get('save') or SAVE_NETS),
              'quit', '.endc', '.end']
    return '\n'.join(lines) + '\n'


SAVE_NETS = ['v(vout)', 'v(vin)', 'v(sw)', 'v(gate)', 'v(n_c201_1)', 'v(vc)', 'v(tri)', 'v(pwm)', 'v(iamp)',
             'v(ovp)', 'v(oc)', 'v(p5v)', 'v(vref)', 'v(vref2)', 'v(ss)', 'v(n_q603_3)', 'v(fuse_i2t)',
             'v(vin_rtn)', 'v(n_f401_2)', 'v(n_f401_1)', 'v(n_r613_2)', 'v(n_r611_2)', 'v(n_c602_1)', 'v(n_c302_2)', 'i(ll101)', 'i(vfuse)', 'i(vload)', 'i(vbat)', 'i(vq603_a)']


def read_raw(path):
    """Minimal reader for ngspice binary .raw files (real data)."""
    with open(path, 'rb') as f:
        data = f.read()
    hdr_end = data.index(b'Binary:\n') + len(b'Binary:\n')
    hdr = data[:hdr_end].decode('latin1').splitlines()
    nvar = int([l for l in hdr if l.startswith('No. Variables:')][0].split(':')[1])
    npts = int([l for l in hdr if l.startswith('No. Points:')][0].split(':')[1])
    i = hdr.index('Variables:')
    names = [hdr[i + 1 + k].split()[1] for k in range(nvar)]
    arr = np.frombuffer(data[hdr_end:hdr_end + 8 * nvar * npts], dtype='<f8').reshape(npts, nvar)
    return {n.lower(): arr[:, k] for k, n in enumerate(names)}


def run(b):
    os.makedirs(OUT, exist_ok=True)
    cir = os.path.join(OUT, b['name'] + '.cir')
    open(cir, 'w').write(netlist(b))
    t0 = time.time()
    p = subprocess.run(['ngspice', '-b', cir], capture_output=True, text=True)
    log = p.stdout + p.stderr
    open(os.path.join(OUT, b['name'] + '.log'), 'w').write(log)
    raw = os.path.join(OUT, b['name'] + '.raw')
    if not os.path.exists(raw):
        print(log[-3000:])
        raise SystemExit(f'{b["name"]}: ngspice failed')
    return read_raw(raw), time.time() - t0


if __name__ == '__main__':
    build_netlist.build(hot_loop_nh=0)
    names = sys.argv[1:] or [b['name'] for b in BENCHES]
    from concurrent.futures import ProcessPoolExecutor
    todo = [b for b in BENCHES if b['name'] in names]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        for b, (d, dt) in zip(todo, ex.map(run, todo)):
            print(f'{b["name"]}: {len(d["time"])} points, t_end {d["time"][-1]*1e3:.2f} ms, {dt:.0f} s, '
                  f'vout end {d["v(vout)"][-1]:.3f} V')
