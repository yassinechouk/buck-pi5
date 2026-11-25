"""Turn the KiCad design (hardware/tools/design.json) into an ngspice netlist.

Every part on the schematic becomes a SPICE element, connected by the
schematic's own net names and pin numbers. Nothing is redrawn by hand: if a
wire changes in KiCad, regenerate design.json and the simulation follows.

Usage: python build_netlist.py  -> writes board.cir next to this file.
The testbenches (run.py) include board.cir and add the battery, the load,
the fuse model and the injected faults.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DESIGN = os.path.join(ROOT, 'hardware', 'tools', 'design.json')

# Ceramic capacitors lose capacitance under DC bias. Effective values at the
# working voltage (X7R, typical manufacturer DC-bias curves), and ESR / ESL.
CAPS = {
    # (lib, value)             : (C effective, ESR, ESL, note)
    ('CP_EEH-ZA1V101P', '100u 35V'): ('100u', '27m', '3n', 'hybrid polymer, 27 mOhm'),
    ('CP_16SVPE470M', '470u 16V'): ('470u', '10m', '2n', 'polymer, 10 mOhm'),
    ('C', '4.7u 50V'): ('2.2u', '5m', '0.6n', '1210 X7R at ~20 V bias'),
    ('C', '22u 16V'): ('12u', '3m', '0.6n', '1210 X7R at 5 V bias'),
    ('C', '1u 50V'): ('0.6u', '10m', '0.6n', 'X7R at ~20 V bias'),
    ('C', '10u 16V'): ('6u', '5m', '0.6n', 'X7R at 5 V bias'),
}

SKIP = {'TestPoint', 'MountingHole_Pad', 'USB_C_12401610E4'}


def node(net):
    if net == 'GND':
        return '0'
    n = net.lower()
    m = re.match(r'net-\((\w+)-pad(\w+)\)', n)
    if m:
        return f'n_{m.group(1)}_{m.group(2)}'
    m = re.match(r'net-\((\w+)-(.+)\)', n)
    if m:
        return f'n_{m.group(1)}_{re.sub(r"[^a-z0-9]", "", m.group(2))}'
    n = n.replace('+5v', 'p5v').split('/')[-1]
    return re.sub(r'[^a-z0-9_]', '_', n)


def value(v):
    v = v.split()[0]
    return v.replace('µ', 'u')


def build(path_out=os.path.join(HERE, 'board.cir'), hot_loop_nh=3.0, overrides=None):
    overrides = overrides or {}
    d = json.load(open(DESIGN))
    pin = {}
    for net, pins in d['nets'].items():
        for p in pins:
            ref, num = p.split('.')
            pin[(ref, num)] = node(net)
    P = lambda ref, n: pin.get((ref, n), f'nc_{ref.lower()}_{n}')

    out = ['* analog-buck-pi5 board netlist, generated from hardware/tools/design.json',
           '* by simulation/ngspice/build_netlist.py - do not edit by hand', '']
    notes = []
    for ref, part in sorted(d['parts'].items()):
        lib = part['lib'].split(':')[-1]
        val = overrides.get(ref, part['value'])
        r = ref.lower()
        if lib in SKIP or ref.startswith('#'):
            continue
        if lib in ('C', 'CP_EEH-ZA1V101P', 'CP_16SVPE470M'):
            a, b = P(ref, '1'), P(ref, '2')
            if (lib, val) in CAPS:
                c, esr, esl, note = CAPS[(lib, val)]
                out += [f'C{r} {a} {r}_x {c}', f'R{r}_esr {r}_x {r}_y {esr}', f'L{r}_esl {r}_y {b} {esl}']
                notes.append(f'{ref} {val}: {c}, {esr}, {esl} ({note})')
            else:
                out.append(f'C{r} {a} {b} {value(val)}')
        elif lib == 'R':
            out.append(f'R{r} {P(ref, "1")} {P(ref, "2")} {value(val)}')
        elif lib == 'R_Shunt_WSK2512':
            # I1 = 1, E1 = 2, E2 = 3, I2 = 4: the sense pads sit at the ends of the element
            out += [f'R{r} {P(ref, "1")} {P(ref, "4")} 10m',
                    f'R{r}_k1 {P(ref, "1")} {P(ref, "2")} 0.1m',
                    f'R{r}_k2 {P(ref, "4")} {P(ref, "3")} 0.1m']
        elif lib.startswith('L_74435583300'):
            out += [f'L{r} {P(ref, "1")} {r}_x 33u', f'R{r}_dcr {r}_x {P(ref, "2")} 13.2m']
        elif lib == 'BSC059N04LS6':
            dnode = P(ref, '5')
            if hot_loop_nh:
                out.append(f'L{r}_loop {dnode} {r}_d {hot_loop_nh}n')
                dnode = f'{r}_d'
            out.append(f'M{r} {dnode} {P(ref, "4")} {P(ref, "1")} BSC059N04LS6')
        elif lib == 'DMP4015SK3':
            out.append(f'M{r} {P(ref, "2")} {P(ref, "1")} {P(ref, "3")} DMP4015SK3')
        elif lib == '2N7002':
            out.append(f'M{r} {P(ref, "3")} {P(ref, "1")} {P(ref, "2")} 2N7002')
        elif lib == 'MMBT3904':
            out.append(f'Q{r} {P(ref, "3")} {P(ref, "1")} {P(ref, "2")} MMBT3904')
        elif lib == 'TN2010H-6G':
            # 0 V probe in series with the anode, to read the crowbar current
            out += [f'V{r}_a {P(ref, "2")} {r}_a 0', f'X{r} {r}_a {P(ref, "1")} {P(ref, "3")} TN2010H']
        elif lib == 'V10P45':
            out.append(f'D{r} {P(ref, "1")} {P(ref, "3")} V10P45')
        elif lib == 'BAT54WS':
            out.append(f'D{r} {P(ref, "2")} {P(ref, "1")} BAT54')
        elif lib == '1N4148W':
            out.append(f'D{r} {P(ref, "2")} {P(ref, "1")} 1N4148')
        elif lib == 'BAT54C':
            out += [f'D{r}a {P(ref, "1")} {P(ref, "3")} BAT54', f'D{r}b {P(ref, "2")} {P(ref, "3")} BAT54']
        elif lib == 'BZX84C12':
            out.append(f'D{r} {P(ref, "1")} {P(ref, "3")} BZX84C12')
        elif lib in ('SMBJ5.0A', 'SMBJ28A'):
            out.append(f'D{r} {P(ref, "2")} {P(ref, "1")} {"SMBJ5V0A" if lib == "SMBJ5.0A" else "SMBJ28A"}')
        elif lib in ('LED_R', 'LED_G'):
            out.append(f'D{r} {P(ref, "2")} {P(ref, "1")} {lib}')
        elif lib == 'TPS28225':
            out.append(f'X{r} ' + ' '.join(P(ref, str(i)) for i in range(1, 9)) + ' TPS28225')
        elif lib in ('TLV9062', 'TLV3202'):
            v, g = P(ref, '8'), P(ref, '4')
            out.append(f'X{r}a {P(ref, "3")} {P(ref, "2")} {v} {g} {P(ref, "1")} {lib}')
            out.append(f'X{r}b {P(ref, "5")} {P(ref, "6")} {v} {g} {P(ref, "7")} {lib}')
        elif lib == 'TL431LI':
            vr = '{vref_' + r + '}'
            out.append(f'X{r} {P(ref, "1")} {P(ref, "2")} {P(ref, "3")} TL431LI vr={vr}')
        elif lib == 'TPS7B6950':
            out.append(f'X{r} {P(ref, "1")} {P(ref, "2")} {P(ref, "3")} TPS7B6950')
        elif lib == 'Fuse_0453010':
            # the I2t fuse model is added by the testbench between these two nodes
            out.append(f'* {ref}: fuse between {P(ref, "1")} and {P(ref, "2")} (see testbench)')
        elif lib == 'XT60PW-M':
            out.append(f'* {ref}: battery + = {P(ref, "1")}, battery - = {P(ref, "2")} (see testbench)')
        else:
            raise SystemExit(f'no model for {ref} ({lib})')

    # The Raspberry Pi 5 is a USB-C sink: 5.1 kOhm Rd on CC1 and CC2
    out += ['* Pi 5 as a USB-C sink: Rd = 5.1 kOhm on each CC line',
            f'Rd_cc1 {P("J701", "A5")} 0 5.1k', f'Rd_cc2 {P("J701", "B5")} 0 5.1k']
    out = [l for l in out]
    hdr = ['* Ceramic and polymer capacitor values used:'] + [f'*   {n}' for n in notes] + ['']
    open(path_out, 'w').write('\n'.join(out[:3] + hdr + out[3:]) + '\n')
    return pin


if __name__ == '__main__':
    pins = build()
    print('wrote', os.path.join(HERE, 'board.cir'))
    print('fuse:', pins[('F401', '1')], pins[('F401', '2')], ' battery:', pins[('J401', '1')], pins[('J401', '2')])
