# 5. Simulation-based verification

Every testbench uses the same schematic as `buck_main.asc`. Only the parameters in the "Simulation (edit here)" block change and, for faults, a few directive lines that inject the defect.

Common settings: `.tran 0 <duration> 0 50n uic`, `.options method=gear` (removes the numerical ringing that the trapezoidal method creates on the shunt signal), LTspice 26.1.

## Testbenches

| Testbench | Parameters | Injected fault |
|---|---|---|
| `tb_normal` | Vin = 25 V, Rload = 10 Ω, +2 A from 20 to 25 ms | — |
| `tb_full_load` | Rload = 1 Ω (5 A), `.step Vin 7 25` | — |
| `tb_load_step` | Rload = 10 Ω, +4.5 A from 20 to 25 ms, `.step Vin 7 25` | — |
| `tb_output_short` | Vin = 25 V | 0.1 Ω switch from `vout` to ground at 15 ms |
| `tb_m1_short` | Vin = 25 V | 10 mΩ switch between `vin` and `sw` (M1 drain-source) at 12 ms |
| `tb_fault_vref` | Vin = 25 V | vref = 3 V instead of 2.5 V |

## Results

| Measurement | Simulated value | Criterion |
|---|---|---|
| Steady-state Vout | 5.173 V | 5.1 – 5.25 V |
| Vout ripple (25 V, 0.5 A) | 10.7 mV p-p | < 50 mV |
| +4.5 A step, Vin = 7 V | dip to 4.94 V | > 4.75 V (Pi 5: −5 %) |
| −4.5 A step, Vin = 7 V | peak 5.41 V | < OVP 5.6 V |
| ±4.5 A step, Vin = 25 V | 5.05 – 5.27 V | same |
| V(iamp) peak, full load | 1.07 V (7 V) / 1.11 V (25 V) | < 1.50 V |
| V(iamp) peak, step at 7 V | 1.397 V | < 1.50 V (100 mV margin) |
| Output short: latch-off | 13 µs, I(L1) peak 8.8 A, fuse intact | latch-off without blowing the fuse |
| M1 shorted: Vout max | 6.2 V | < 6.5 V |
| M1 shorted: crowbar current | 335 A peak | SCR I_TSM > 300 A |
| M1 shorted: fuse opening | 0.31 ms after the fault | < 1 ms |
| vref = 3 V: Vout max | 5.58 V, then OVP + crowbar | < 6 V |

## Board-level simulation

The testbenches above use the design model. The same cases, plus start-up at 7 / 12 / 26 V, light load, dropout and the switch-node edges, are run again on the netlist generated from the KiCad schematic, with models of the real parts (TPS28225, TLV9062, TLV3202, TL431LI, TPS7B6950, TN2010H, Q602): [09_board_simulation.md](09_board_simulation.md). That run changed three resistor values on the board (R202, R309, R611).

## Reverse polarity

Checked on the main schematic by reversing V1: M2 stays off and no current flows into the converter.

## Simulation notes

- At the very first time step (`uic`), the input capacitor charges instantly, producing a non-physical current spike in S1. It is excluded from the measurements (t < 50 µs).
- LTspice reports "Changing Tseed" and "Simulation tolerance relaxed" warnings at start-up, caused by the near-ideal edges of B1 and of the triangle. They do not affect the results.
- The `.raw` files range from 20 to 90 MB. They are not committed: regenerate them by running the testbenches (≈ 10 to 50 s each).
