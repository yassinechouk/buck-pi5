# 9. Board-level simulation (ngspice)

The LTspice testbenches ([05_verification.md](05_verification.md)) validate the *design
model*: an ideal gate driver, an ideal triangle, ideal 2.5 V references and generic
transistors. The board is different in several places ([07_hardware_design.md](07_hardware_design.md),
last table). This chapter simulates the **board itself**: the SPICE netlist is generated
from the KiCad schematic, so every part and every wire of the eight sheets is in the
circuit, each with a model of the real part.

Files: [`simulation/ngspice/`](../simulation/ngspice/). ngspice 42, about 15 minutes for
all testbenches on two cores.

![Start-up](../images/hw_startup.png)

## How the netlist is built

`build_netlist.py` reads [`design.json`](../simulation/ngspice/design.json), the list of every part and net of the KiCad schematic,
and emits one SPICE element per schematic part, connected by the KiCad net names and the
manufacturer pin numbers. Nothing is redrawn by hand: when a value changes in KiCad, the
simulation follows. Only three things are added by the testbench: the battery
(20 mΩ, 150 nH of cable, 100 µs hot-plug ramp), the fuse model and the load. The Pi 5 is
represented as a USB-C sink (5.1 kΩ on each CC line) plus the load.

The ceramic capacitors are entered at their DC-biased value (for example 4.7 µF 50 V
1210 → 2.2 µF at ≈ 20 V), and every electrolytic or polymer capacitor has its ESR and ESL.

## Part models

No vendor SPICE model could be downloaded where this was written, so each model is fitted
to the datasheet values written next to it in [`models/parts.lib`](../simulation/ngspice/models/parts.lib).

| Part | Model | Fitted to |
|---|---|---|
| Q101 BSC059N04LS6 | VDMOS | R_DS(on) 6.8 mΩ at 4.5 V, V_th 2.0 V, Ciss / Coss / Crss, R_G 2.2 Ω. Gate-charge test of the model: Q_G(0–4.5 V) 5.2 nC (datasheet 4.6), Q_GD 1.6 nC (1.4), plateau 3.1 V (3.2) |
| D101 V10P45 | diode | V_F 0.34 V at 5 A and 0.41 V at 10 A (two-point fit), 2.5 nF junction capacitance (assumed) |
| U201 TPS28225 | behavioral | UVLO 3.5 V, EN/PG threshold, 14 ns delay, UGATE 1 Ω source / 1 Ω sink, internal bootstrap diode (≤ 1 V at 100 mA). LGATE unused, as on the board |
| U301, U601 TLV9062 | behavioral | 10 MHz GBW, 6.5 V/µs, 100 dB, rail-to-rail output, anti-windup |
| U302, U602 TLV3202 | behavioral | ≈ 40 ns propagation delay, push-pull output |
| U303, U603 TL431LI | behavioral | 2.495 V, 0.2 Ω dynamic impedance |
| U501 TPS7B6950 | behavioral | 5 V, transconductance loop, dropout |
| Q603 TN2010H-6G | two-transistor SCR | gate trigger from the gate network, V_TM ≈ 1.6 V at 40 A |
| Q401, Q601/Q604, Q602, diodes, TVS, LEDs | VDMOS, public BJT / diode models | datasheet V_BR, V_F, R_DS(on) |
| F401 | switch + I²t integrator | 5.6 mΩ cold, opens when ∫i²dt reaches the 26 A²s melting I²t |
| L101 | 33 µH + 13.2 mΩ | **no saturation** (see limits) |

## Testbenches and results

All at 25 °C. Values measured by `analyze.py` and stored in
[`results.json`](../simulation/ngspice/results.json).

| Testbench | Conditions | Result | Criterion |
|---|---|---|---|
| `startup_7v` | 7 V (empty 2S), 5 A | VOUT 5.154 V, 7.0 mV p-p, η = 94.7 %, duty 78 % | 5.1–5.25 V, < 50 mV |
| `startup_12v` | 12 V, 5 A | VOUT 5.154 V, 9.3 mV p-p, η = 93.4 % | same |
| `startup_26v` | 26 V (full 6S), 5 A | VOUT 5.154 V, 12.1 mV p-p, η = 91.6 % | same |
| `dropout_6v` | 6 V, 5 A (below the 2S minimum) | VOUT 5.151 V, duty 91 %, V_C 3.74 V | still regulates |
| `light_26v` | 26 V, 0.1 A (discontinuous mode) | VOUT 5.154 V; C201 ≥ 4.76 V | bootstrap refreshed |
| `step_7v` | 0.5 → 5 → 0.5 A at 7 V | 4.875 – 5.409 V; IAMP peak 1.497 V | > 4.75 V, < 5.59 V, < 1.598 V |
| `step_26v` | 0.5 → 5 → 0.5 A at 26 V | 5.032 – 5.261 V; IAMP peak 1.221 V | same |
| `output_short` | 0.1 Ω on VOUT at 26 V | latched in 13.4 µs, I(L101) peak 8.4 A, fuse intact | latch-off, fuse intact |
| `m1_short` | Q101 drain–source short at 26 V | VOUT ≤ 6.10 V, SCR fires 52 µs after the fault, fuse opens 0.78 ms after | < 6.5 V, fuse open < 1 ms |
| `fault_vref` | U303 at 3.0 V instead of 2.495 V | OVP at 5.57 V (5.04 ms), switching stops, fuse intact | < 6 V |
| `switching_26v` | 26 V, 5 A, 3 nH hot loop, 2 ns steps | SW 26.6 V max, BOOT 31.5 V max, rise 3.6 ns | BOOT < 33 V (abs. max) |

Common results: the oscillator runs at 99.0 kHz between 0.97 and 4.02 V, VREF is 2.4955 V,
the gate sees V_GS = 4.75–4.90 V from 0.1 A to 5 A. At 14 ms the soft-start capacitor is
still 0.2 % below VREF, so the start-up benches read 5.154 V; VOUT reaches the 5.165 V
setpoint by 22 ms (end of the load-step benches).

![Load steps](../images/hw_load_step.png)

## What the simulation changed on the board

### 1. Duty clamp and current limit (R309, R611)

With the first values (R309 = 3.3 kΩ, R611 = 6.65 kΩ), the 0.5 → 5 A step at 7 V
**tripped the latched current limit**: the battery stayed connected but the output
latched off. The cause is the duty clamp that the bootstrap driver needs, which the
LTspice model did not have:

| Variant (7 V step) | V_C max | IAMP peak | I(L101) peak | Outcome |
|---|---|---|---|---|
| Model without clamp (reference) | 3.87 V | 1.417 V | 7.1 A | — |
| First clamp, R309 = 3.3 kΩ | 3.63 V (clamped ≈ 180 µs) | 1.606 V | 8.0 A | trips a 1.50 V or 1.60 V limit |
| R309 = 3.9 kΩ | 3.75 V | 1.503 V | 7.5 A | trips a 1.50 V limit |
| **R309 = 3.9 kΩ, R611 = 5.62 kΩ (board)** | 3.75 V | 1.497 V | 7.5 A | **100 mV below the 1.598 V threshold** |

While V_C sits on the clamp, the duty cycle cannot rise, the output dips longer, the error
amplifier winds up and the inductor current overshoots once the output recovers. Raising
the clamp (R309 3.3 → 3.9 kΩ: D ≤ 96 % instead of ≈ 90 %) and the current limit
(R611 6.65 → 5.62 kΩ: 1.60 V, 8.0 A) restores the 100 mV margin the LTspice design had.
The cost: an output short now peaks at 8.4 A instead of 8.1 A, still far below the 15 A
saturation current of L101. The clamp still guarantees an off-time of ≥ 0.35 µs: at 5.5 V
input it holds the duty at 96 % (VOUT then drops to 4.98 V) with C201 at 4.75 V.

The variants in this table were run with the limit disabled where needed (R611 = 1 Ω)
to read the true peak, and before R202 was changed (4.7 Ω), which does not affect the loop.

### 2. Switch-node ringing (R202)

With R202 = 4.7 Ω and a 3 nH hot loop, Q101 turns on in 1.4 ns and the loop rings:

| R202 | Hot loop | SW max | BOOT max | Rise time |
|---|---|---|---|---|
| 4.7 Ω | 3 nH | 40.7 V | 45.6 V | 1.4 ns |
| 4.7 Ω | 1.5 nH | 36.5 V | 41.4 V | 1.3 ns |
| 10 Ω | 3 nH | 34.5 V | 39.5 V | 1.6 ns |
| **22 Ω (board)** | 3 nH | 26.6 V | 31.5 V | 3.6 ns |
| 22 Ω | 1.5 nH | 26.2 V | 31.1 V | 9.9 ns |

The TPS28225 BOOT pin is rated 33 V. At 26 V input it already sits at ≈ 30.9 V before any
ringing, so the turn-on overshoot has to stay below ≈ 2 V. R202 = 22 Ω does that in
simulation and costs 0.3 % of efficiency at 26 V (91.9 → 91.6 %). This is the margin that
most needs checking on the prototype, with a short ground-spring probe on SW at 26 V.

![Switch node](../images/hw_switching.png)

## Findings kept as they are

- **Bootstrap with UGATE only.** C201 recharges through D101 every cycle. At 0.1 A the
  converter runs in discontinuous mode and the switch node rings up to VOUT after the
  inductor current reaches zero, but C201 still stays at ≥ 4.76 V: the diode conduction
  interval of each cycle is enough.
- **Every OVP trip fires the crowbar.** Q602 is driven straight from the OVP comparator,
  which switches rail to rail in ≈ 40 ns, so the SCR fires on any OVP event, not only on
  a shorted Q101. In `fault_vref` the SCR discharges the output capacitors (200 A peak,
  I²t 0.46 A²s) while the converter latches off, and the fuse survives (0.28 A²s of
  26 A²s). The LTspice `tb_fault_vref` also ended with OVP + crowbar.
- **Crowbar dI/dt.** When the SCR fires, the output capacitors discharge into it at
  ≈ 1 000 A/µs in the model, limited only by their ESL (2 nH each). The TN2010H is rated
  100 A/µs. The PCB trace from C108/C109 to Q603 adds inductance that the model does not
  have, so the real rate is lower, but probably still above the rating. For a shorted
  Q101 this does not matter much: an SCR that fails does so short-circuit, which still
  blows the fuse. It matters for the OVP-only events above, which the board is meant to
  survive. A ≈ 100 nH inductor in series with the anode (6 V / 100 nH = 60 A/µs) would
  bring it within the rating; it is not on the board yet.
- **Q101 shorted.** The output never exceeds 6.10 V and the fuse opens 0.78 ms after the
  fault. The SCR I²t over the first millisecond is 37 A²s, below its 162 A²s rating.

![Faults](../images/hw_faults.png)

## Limits of this simulation

- Models are **fitted to datasheet values**, not vendor models; temperature is 25 °C only.
- **L101 does not saturate** in the model. In `m1_short` the inductor current reaches 260 A
  and keeps circulating through the SCR and the input TVS after the fuse opens; the real
  inductor saturates above 15 A, which makes the fuse open sooner and stores less energy.
  The VOUT maximum (set before the current gets large) is not affected.
- The PCB is represented only by a lumped 3 nH hot-loop inductance in `switching_26v`.
  No other trace inductance, no coupling, no thermal effects.
- The TPS28225 PWM 3-state window (1.0–3.8 V for more than 250 ns) is not modelled: the
  PWM comparator edges take a few ns.
- Faults are injected one at a time; component tolerances (0.5 % references, 1 %
  resistors, capacitor spread) are not swept.
