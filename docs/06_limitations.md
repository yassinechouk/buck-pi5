# 6. Known limitations and next steps

This project is validated **in simulation only**. Here is what separates the model from a real build.

## Model idealizations

| Element | In simulation | In reality |
|---|---|---|
| Gate drive | Ideal source B1, near-instant edges | TPS28225 bootstrap driver on the 5 V rail: rise time, bootstrap capacitor, upper-only operation |
| `vcc` (5 V) | Ideal source | Must be generated on the board from Vin (regulator) |
| `vref`, `vref1` (2.5 V) | Ideal sources | Precision reference (e.g. TL431): its drift shows up directly on Vout |
| 1–4 V triangle | Ideal PULSE source | Analog oscillator (e.g. comparator-based), with amplitude and frequency drift |
| Op-amps | `UniversalOpAmp2` | Real rail-to-rail op-amp: gain-bandwidth, slew rate, offset |
| M1, D1, SCR | Generic models | Real parts with their capacitances and recovery |
| Layout parasitics | None | Power-loop inductance: spikes on the switch node |

## Minimum input voltage

- The **model** works from **7 V** (discharged 2S LiPo): below that, the duty cycle saturates and the load transient is no longer handled.
- The real driver (**TPS28225**) runs from the 5 V `vcc` rail (UVLO 3.5 V typical), so it does not raise the minimum input voltage. The limit becomes the dropout of the Vin → 5 V regulator (part still to be chosen), which must stay below 2 V to keep 2S support. An IR2104 was considered first: its 8.9 V UVLO would have raised the minimum to ≈ 10.5 V (3S at least).

## Deliberate choices

- **No UVLO**: the battery is not protected against deep discharge. This is a choice: the priority is the Pi 5, then the converter. A BMS on the battery is recommended.
- **Latched current limit** (not cycle-by-cycle): after a short, power must be removed and re-applied.
- **Destructive crowbar**: after an M1 failure, the fuse (and M1) must be replaced.

## Next steps

1. KiCad capture with real parts: 40 V logic-level NMOS, 45 V Schottky, SCR, TL431, triangle oscillator, `vcc` regulator (gate-drive sheet done, TPS28225).
2. Re-simulate the gate drive with a real TPS28225 model, including upper-only operation.
3. PCB layout: smallest possible Vin – M1 – D1 – C2 loop, continuous ground plane, Kelvin-connected shunt rs, analog section kept away from the switch node.
