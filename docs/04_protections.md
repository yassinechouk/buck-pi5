# 4. Protections

## 4.1 Fuse (S1)

In LTspice, the fuse is a `SW` switch driven by an **I²t thermal model**:
- B2 injects a current proportional to I(S1)² into R13 = 1 Ω / C9 = 36 mF (36 ms time constant, standing in for heating);
- B3 and C10 form a latch that trips once the heating exceeds the threshold (≈ 9.5 A RMS equivalent);
- B4 opens S1 permanently (signal `ctl`).

The model behaves like a real fuse: it survives a short overload (start-up, load step), but blows within a few hundred µs under the crowbar current.

## 4.2 Reverse polarity (M2)

A PMOS **M2** sits in series in the **+** rail after the fuse:
- **battery the right way round**: the body diode conducts first, the gate (pulled to ground by R14 = 47 kΩ) goes negative relative to the source, and M2 turns fully on with a small drop;
- **battery reversed**: V_GS ≥ 0 and the body diode is reverse-biased, so no current flows;
- the **D3 = 12 V** Zener limits V_GS when Vin reaches 26 V (typical V_GS max ±20 V).

There is no reverse-polarity protection on the output: the output is a USB-C connector, which cannot be plugged in backwards electrically.

## 4.3 Overvoltage protection, OVP (U2)

- Divider **R10 = 124 kΩ / R9 = 100 kΩ**: 5.6 V at the output gives 2.5 V, compared with `vref1` = 2.5 V.
- **C8 = 470 pF** filters the divider (τ ≈ 26 µs). The OVP thus ignores switching spikes and reacts only to a real rise of the average voltage.
- **TBAT54** diode (U3): clamps the comparator input.
- **Latch R11 / D2**: once tripped, `ovp` stays high until power is removed.
- **U4 (2N7002)** pulls `vc` to 0, which zeroes the duty cycle and stops the PWM.

## 4.4 Crowbar (Q1/Q2)

If M1 is shorted, the output follows Vin (up to 26 V): stopping the PWM no longer helps. The output must then be **shorted on purpose** to blow the fuse.

- **SCR modeled** with two transistors (Q1 PNP / Q2 NPN), since LTspice has no native thyristor. Once triggered, the pair latches on.
- **Gate drive** through **R16 = 100 Ω** and a **D6 = 2.7 V Zener** from `ovp`: the SCR only fires when `ovp` > ≈ 3.4 V, i.e. *after* the OVP has latched (≈ 3.1 V). For an overvoltage the loop can still stop, only the OVP acts and the fuse survives.
- **R15 = 1 kΩ**: gate-cathode resistor (prevents spurious triggering).

Simulated result (M1 shorted at 25 V): Vout peaks at **6.2 V**, crowbar current peaks at **335 A**, and the fuse opens ≈ 0.3 ms after the fault. A real SCR must handle **I_TSM > 300 A** and **di/dt ≥ 100 A/µs**.

The **D4** TVS on the output stays in place as a complement for very fast spikes.

## 4.5 Current sensing and current limit

**Sensing**:
- **rs = 10 mΩ** low-side shunt: V(isense) = −0.01 · I;
- **R18 = 1 kΩ / C11 = 150 pF** filter, loaded by R19 (τ ≈ 136 ns, gain ×0.91), which removes the recovery spikes at each switching edge;
- **U5** inverting amplifier, R20/R19 = 220k/10k = −22. Overall gain: **0.2 V/A** on `iamp`.

**Limit (latched, not cycle-by-cycle)**:
- **U6** compares `iamp` with a threshold derived from vref by **R21 = 6.65 kΩ / R22 = 10 kΩ**: 2.5 · 10/16.65 = **1.50 V, i.e. 7.5 A**;
- **latch R17/R23/D5**: once tripped, `oc` stays at ≈ 2.2 V or more. The start-up glitch (0.95 V) is not enough to set it;
- **U7 (2N7002)** pulls `vc` to 0.

**Choosing the threshold**: at 1.40 V (7 A), the 0.5 → 5 A step at Vin = 7 V reached 1.397 V, leaving only 3 mV of margin. Raising the threshold to 1.50 V gives 100 mV of margin, and an output short is still cut off with only an 8.8 A peak.

**On the board: 1.60 V (8.0 A).** The board-level simulation ([09_board_simulation.md](09_board_simulation.md)) adds what this model leaves out, mainly the duty clamp that the bootstrap driver needs. With it, the same 7 V step reached 1.50 V and tripped the limit. The hardware therefore uses R611 = 5.62 kΩ (threshold 1.60 V, 8.0 A) and a higher duty clamp; the step then peaks at 1.50 V, 100 mV below the threshold.
