# 6. Known limitations and next steps

This project is validated **in simulation only**. Here is what separates the model from a real build.

## Model idealizations

| Element | In simulation | In reality |
|---|---|---|
| Gate drive | Ideal source B1, near-instant edges | IR2104 bootstrap driver: rise time, UVLO, bootstrap capacitor |
| `vcc` (5 V) | Ideal source | Must be generated on the board from Vin (regulator) |
| `vref`, `vref1` (2.5 V) | Ideal sources | Precision reference (e.g. TL431): its drift shows up directly on Vout |
| 1–4 V triangle | Ideal PULSE source | Analog oscillator (e.g. comparator-based), with amplitude and frequency drift |
| Op-amps | `UniversalOpAmp2` | Real rail-to-rail op-amp: gain-bandwidth, slew rate, offset |
| M1, D1, SCR | Generic models | Real parts with their capacitances and recovery |
| Layout parasitics | None | Power-loop inductance: spikes on the switch node |

## Minimum input voltage

- The **model** works from **7 V** (discharged 2S LiPo): below that, the duty cycle saturates and the load transient is no longer handled.
- With an **IR2104** supplied from Vin, the driver UVLO (8.9 V typical, 9.8 V max) raises the real minimum to **≈ 10.5 V**, i.e. a 3S battery at least. Keeping 2S support would require powering the driver from a small boost converter.

## Deliberate choices

- **No UVLO**: the battery is not protected against deep discharge. This is a choice: the priority is the Pi 5, then the converter. A BMS on the battery is recommended.
- **Latched current limit** (not cycle-by-cycle): after a short, power must be removed and re-applied.
- **Destructive crowbar**: after an M1 failure, the fuse (and M1) must be replaced.

## Next steps

1. KiCad capture with real parts: IR2104, 40–60 V NMOS, 45 V Schottky, SCR, TL431, triangle oscillator, `vcc` regulator.
2. Re-simulate the gate drive with Infineon's IR2104 SPICE model.
3. PCB layout: smallest possible Vin – M1 – D1 – C2 loop, continuous ground plane, Kelvin-connected shunt rs, analog section kept away from the switch node.
