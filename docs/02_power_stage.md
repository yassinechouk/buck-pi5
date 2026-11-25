# 2. Power stage

## Topology

Asynchronous buck: high-side NMOS **M1**, freewheeling Schottky diode **D1**, inductor **L1**, output capacitor **C1**. An RC snubber (**R7** 4.7 Ω / **C7** 1 nF) damps ringing on the switch node.

## Duty cycle

In continuous conduction, with a diode drop V_D ≈ 0.4 V:

D = (Vout + V_D) / (Vin + V_D)

| Vin | D |
|---|---|
| 7 V (2S, discharged) | ≈ 0.75 |
| 25 V (6S, charged) | ≈ 0.22 |

## Inductor L1 = 33 µH (Rser 8 mΩ)

Current ripple: ΔI = Vout · (1 − D) / (L · f)

| Vin | Calculated ΔI | Simulated ΔI (5 A) |
|---|---|---|
| 7 V | ≈ 0.4 A | 0.36 A |
| 25 V | ≈ 1.24 A | 1.35 A |

The worst case is at maximum Vin: peak current ≈ 5 + 1.35/2 ≈ 5.7 A (5.85 A simulated). The real inductor therefore needs a **saturation current ≥ 8 A**, to keep margin up to the 7.5 A current-limit threshold (8.0 A on the board; the chosen inductor saturates at 15 A).

## Output capacitor C1 = 1000 µF (ESR 5 mΩ)

- Ripple from the capacitance: ΔI / (8 f C) ≈ 1.6 mV at 25 V.
- Ripple from the ESR: ΔI · ESR ≈ 6 mV.
- Simulated: **10.7 mV peak-to-peak** at 0.5 A. At this load the inductor current becomes discontinuous, so the waveform differs from the textbook triangle.

The large value of C1 is driven by the **load transient** at Vin = 7 V, not by the ripple. With a duty cycle near 0.75, the inductor current rises slowly (slope (Vin − Vout)/L) during a +4.5 A step. With a smaller value, the voltage dip also tripped the current limit.

LC resonance: f₀ = 1 / (2π √(L·C)) ≈ **876 Hz**.

## Input capacitor C2 = 100 µF, 35 V (ESR 50 mΩ)

It supplies M1's pulsed current. The input RMS current peaks near D = 0.5: I_rms ≈ I_out · √(D(1−D)) ≈ 2.5 A. A real build needs low-ESR capacitors rated for this RMS current, plus ceramics as close as possible to M1/D1.

## Semiconductors (for a real build)

| Part | Constraint | Target |
|---|---|---|
| M1 (NMOS) | V_DS ≥ 26 V + spikes → **≥ 40 V**, peak I_D ≈ 6 A, low R_DS(on) | 40 V **logic-level** MOSFET with R_DS(on) specified at V_GS = 4.5 V (the driver runs from the 5 V rail) |
| D1 (Schottky) | V_R ≥ **40 V**, average current ≈ 4 A (at 25 V: I·(1−D)) | 45 V / 5 A Schottky or larger |
| D4 (output TVS) | Clamps above 6.8 V | 5 V unidirectional TVS |

## Gate drive

In simulation, the gate is driven by an **ideal behavioral source B1**: 0 or 5 V depending on the `vc` / `tri` comparison. This is the main idealization of the project (see [06_limitations.md](06_limitations.md)). For a real build, the choice is a **TPS28225 bootstrap driver** (TI, SOIC-8), supplied from the same **5 V rail** as the control circuitry (`vcc`):
- VDD 4.5–8 V, UVLO 3.5 V typical: no step-up supply is needed, so 2S batteries stay supported (the IR2104 considered first needs 10–20 V);
- internal bootstrap diode; bootstrap capacitor 220 nF between BOOT and PHASE;
- only UGATE is used, LGATE is left unconnected (asynchronous buck). The datasheet describes the device for complementary MOSFET pairs, so upper-only operation still has to be confirmed in simulation;
- gate resistor 4.7 Ω, to be tuned on switch-node ringing;
- EN/PG pulled up to 5 V (100 kΩ); the protections can pull it low to force the gate off;
- the gate only sees ≈ 5 V, so M1 must be logic-level;
- voltage margin is tight: the recommended power-stage input is 32 V − VDD (≈ 27 V with VDD = 5 V) against Vin max = 26 V, so the power loop must be short and switch-node spikes kept low (gate resistor, snubber if needed).
