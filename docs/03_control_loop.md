# 3. Control loop

## Analog PWM modulation

- **Triangle** `tri`: 1 → 4 V at 100 kHz (ramp amplitude V_ramp = 3 V).
- **Comparator** (B1): the gate is on while `vc > tri`. The duty cycle is therefore D = (vc − 1) / 3.
- Modulator + power stage gain: Vin / V_ramp, i.e. from 2.3 (7 V) to 8.7 (26 V). The loop gain thus changes by a factor of ≈ 3.7 across the input range, and the compensation must stay stable at both ends.

## Setpoint

Divider **R2 = 107 kΩ** (top) / **R3 = 100 kΩ** (bottom), reference **vref = 2.5 V**:

Vout = 2.5 · (1 + 107/100) = **5.175 V**

A setpoint slightly above 5.0 V makes up for the drop in the cable and USB-C connector at 5 A.

## Type III compensation (U1)

The output LC filter creates a double pole at 876 Hz (−180° of phase). A type III compensator adds **two zeros** to recover phase around crossover, and **two poles** to attenuate switching noise.

| Element | Values | Frequency |
|---|---|---|
| Zero 1 | R5 · C3 = 120 kΩ · 1.8 nF | ≈ 740 Hz |
| Zero 2 | (R2 + R6) · C5 = 110 kΩ · 1 nF | ≈ 1.4 kHz |
| Pole 1 | R6 · C5 = 3.3 kΩ · 1 nF | ≈ 48 kHz |
| Pole 2 | R5 · C6 = 120 kΩ · 22 pF | ≈ 60 kHz |
| Integrator | pole at the origin (C3 + C6) | — |

The two zeros bracket the LC resonance. The two poles sit near f_sw/2 to cut the 100 kHz ripple.

Stability is checked in the time domain: the responses to the 0.5 ↔ 5 A step at 7 V and 25 V are damped, with no sustained oscillation ([05_verification.md](05_verification.md)). The most pronounced ringing appears at 7 V, where the loop gain is lowest. This behavior is expected.

## Soft-start

R4 = 100 kΩ / C4 = 22 nF ramps the setpoint up slowly (τ = 2.2 ms, output settled in ≈ 10 ms). This limits the inrush current into C1 (1000 µF), which adds to the load current during start-up.

During a full-load (5 A) start-up, V(iamp) stays below 1.05 V, well under the 1.50 V threshold.
