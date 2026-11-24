# 7. Hardware design (KiCad)

This chapter turns the LTspice model into a schematic with real, orderable parts. It records why each part was chosen, the numbers that justify it, and every place where the hardware differs from the simulated circuit.

Schematic: [`docs/hardware/schematic.pdf`](hardware/schematic.pdf) (KiCad 10 project in [`hardware/kicad/`](../hardware/kicad/)).
Bill of materials: [`hardware/bom/analog-buck-pi5_bom.csv`](../hardware/bom/analog-buck-pi5_bom.csv).

## Sheet structure

| Sheet | Contents | Status |
|---|---|---|
| root | One block per function and the signals between them | done |
| `power_stage` | Q101, D101, L101, input and output capacitors, snubber, shunt R103, output TVS | done |
| `gate_drive` | TPS28225 driver on the 5 V rail, bootstrap capacitor, gate resistor | done |
| `control` | 2.495 V reference, soft-start, type III error amplifier, 100 kHz triangle oscillator, duty clamp, PWM comparator | done |
| `input_protection` | Fuse, reverse-polarity PMOS | next |
| `bias_supply` | Vin → +5 V regulator for the control circuitry and the driver | next |
| `protection` | OVP, crowbar, latched current limit | next |
| `output` | USB-C connector | next |

Reference designators are numbered per sheet: 1xx power stage, 2xx gate drive, 3xx control.

## Gate drive: one 5 V rail for the control and the driver

The IR2104 considered first needs a 10–20 V supply (UVLO 8.9 V typical). Deriving that from a 2S battery (7 V) would require a boost stage. The TPS28225 runs from **4.5–8 V (UVLO 3.5 V typical)**, so the same 5 V rail that already supplies the control circuitry also supplies the driver, and 2S support is kept without a boost.

| Item | Value | Reason |
|---|---|---|
| U201 | TPS28225D (SOIC-8) | 5 V supply, internal bootstrap diode, UGATE 2 A source / 2 A sink |
| C201 (bootstrap) | 220 nF X7R | Q101 needs 4.6 nC: droop ≈ 4.6 nC / 220 nF ≈ 21 mV per cycle |
| C202 (VDD) | 1 µF X7R | Datasheet range 0.22–4.7 µF |
| R202 (gate) | 4.7 Ω | Slows the switch-node edge; to be tuned on the board |
| R201 (EN/PG) | 100 kΩ pull-up | Datasheet: ≥ 20 kΩ. A protection latch can pull EN/PG low |
| LGATE | not connected | Asynchronous buck: no low-side MOSFET |

Points to watch:
- The power-stage input is rated **32 V − VDD (≈ 27 V)**, against Vin max = 26 V. The switch-node overshoot must stay small: short hot loop, R202, snubber R102/C107.
- The datasheet describes the device for complementary MOSFET pairs. Using UGATE only is an engineering choice that still has to be confirmed in simulation.
- The gate sees ≈ 5 V, so Q101 must be **logic-level**, with R_DS(on) specified at V_GS = 4.5 V.

## Power stage

| Ref | Part | Key datasheet values | Check against the design |
|---|---|---|---|
| Q101 | Infineon BSC059N04LS6 (TDSON-8) | 40 V, R_DS(on) 8.4 mΩ max at 4.5 V, Q_G(0–4.5 V) 4.6 nC | 40 V ≥ 26 V + overshoot. Conduction ≈ 4.5² × 8.4 mΩ × 1.5 (hot) ≈ 0.26 W at 7 V / 5 A |
| D101 | Vishay V10P45 (TO-277A) | 45 V, 10 A, V_F 0.34 V typ at 5 A | Average current 3.95 A at 26 V: ≈ 1.3 W. Needs a copper area under the tab |
| L101 | Würth 74435583300 (WE-HCI 2212) | 33 µH, I_SAT 15 A, I_R 11.5 A, R_DC 13.2 mΩ | Peak 5.7 A in normal operation, 7.5 A current limit, 8.8 A on a short: all below I_SAT. Copper loss ≈ 0.33 W |
| C101, C102 | Panasonic EEH-ZA1V101P | 100 µF 35 V hybrid, 27 mΩ, 2.3 A rms each | Input ripple current ≈ 2.5 A rms at D = 0.5: two in parallel (4.6 A) |
| C103–C105 | 4.7 µF 50 V X7R 1210 | — | Take the high-frequency part of the input current. Lose capacitance under 26 V of DC bias, so three are used |
| C106 | 100 nF 50 V X7R 0603 | — | Closest capacitor to the Q101 drain, smallest loop |
| C108, C109 | Panasonic 16SVPE470M | 470 µF 16 V polymer, 10 mΩ, 6.1 A rms each | 940 µF and 5 mΩ in total, as in the model (1000 µF, 5 mΩ) |
| C110, C111 | 22 µF 16 V X7R 1210 | — | Not in the model: high-frequency decoupling at the output |
| R103 | Vishay WSK2512R0100FEA | 10 mΩ 1 % 1 W, 4-terminal | ≈ 0.21 W at 7 V / 5 A. Kelvin pads E1/E2 go to the current-limit amplifier |
| R102 + C107 | 4.7 Ω 1206 + 1 nF C0G 100 V | — | Snubber from the model. R102 dissipates C·V²·f ≈ 68 mW at 26 V |
| D102 | Littelfuse SMBJ5.0A | V_RWM 5 V, V_BR 6.4 V min | Output TVS from the model |
| R101 | 10 kΩ gate–source | — | Keeps Q101 off while the driver is unpowered. Not in the model |

**Shunt position.** As in the LTspice model, R103 sits in the input return between `VIN_RTN` (battery −, input capacitors) and `GND`. It therefore carries the Q101 current pulses, which the latched current limit compares to 7.5 A. A consequence for the layout: R103 is inside the hot loop (C103–C106 → Q101 → D101 → R103), so its footprint must be compact and low-inductance, and it must be the only link between `GND` and `VIN_RTN`.

### First-order loss budget (typical datasheet values, to be confirmed)

| Loss | 7 V in, 5 A | 26 V in, 5 A |
|---|---|---|
| Q101 conduction | 0.26 W | 0.07 W |
| Q101 switching | small | ≈ 0.2 W (estimate) |
| D101 conduction | 0.31 W | 1.34 W |
| L101 copper | 0.33 W | 0.33 W |
| R103 shunt | 0.21 W | 0.05 W |
| Snubber | 0.01 W | 0.07 W |
| **Total (power stage)** | **≈ 1.1 W** | **≈ 2.1 W** |
| Efficiency (25.9 W out) | ≈ 96 % | ≈ 92 % |

The bias regulator (Vin → 5 V) is not included yet. Its loss grows with Vin and will lower the efficiency at 26 V.

## Control

| Function | Parts | Numbers |
|---|---|---|
| Reference | U303 TL431LIB (0.5 %), R301 1 kΩ | V_REF = 2.495 V, cathode current 2.5 mA (min 1 mA) |
| Setpoint | R303 107 kΩ / R304 100 kΩ, 0.1 % | V_OUT = 2.495 × (1 + 107/100) = **5.165 V** (model: 5.175 V with an ideal 2.5 V) |
| Soft-start | R302 100 kΩ, C301 22 nF | τ = 2.2 ms (unchanged) |
| Error amplifier | U301A TLV9062 (10 MHz, 6.5 V/µs, RRIO) | Type III values unchanged from the model (see [03_control_loop.md](03_control_loop.md)) |
| Oscillator | U302A TLV3202 (Schmitt), U301B TLV9062 (integrator) | Thresholds V_REF ± V_REF·R310/R311 = 1.0 / 4.0 V; f = 1 / (2.4 · R312 · C305) = 101 kHz |
| PWM comparator | U302B TLV3202 (40 ns, push-pull) | Delay 40 ns = 0.4 % of the period; output drives the TPS28225 PWM input directly |
| Duty clamp | R307 10 kΩ, D301 BAT54WS, R308/R309 | V_C limited to ≈ 3.7–3.8 V, so D ≤ ≈ 93 % |

**Why a duty clamp.** In the model the gate driver was ideal and could stay on at 100 % duty. A bootstrap driver cannot: C201 only recharges while D101 conducts. Clamping V_C below the top of the triangle (4 V) guarantees a short off-time every cycle. At Vin = 7 V and 5 A the loop needs D ≈ 0.82, so 93 % leaves margin for load steps.

**Why R307.** In the model, the OVP and the current limit pull `vc` to 0 V with a 2N7002, which would short the op-amp output on a real board. R307 separates the op-amp output (`VC_OUT`) from the comparator input (`VC`): the protections now pull down a 10 kΩ node (0.5 mA) instead of fighting the TLV9062.

## Differences from the simulated circuit

| Change | Reason | Action |
|---|---|---|
| Ideal driver B1 → TPS28225 on 5 V, gate ≈ 5 V | Real part, keeps 2S support | Re-simulate with a TPS28225 model |
| Duty clamp D301/R308/R309 and isolation resistor R307 | Bootstrap refresh, protections pulling `VC` | Re-simulate the load step at 7 V and the fault cases |
| V_REF 2.5 V → 2.495 V (TL431) | Real reference | V_OUT 5.165 V instead of 5.175 V |
| Ideal triangle → oscillator U302A + U301B | Real circuit | Check amplitude and frequency drift |
| R101 gate pull-down, C110/C111 output ceramics | Good practice | Negligible effect on the loop, to confirm |

## ERC status

The schematic is checked with KiCad's ERC. The remaining items are all expected until the next sheets exist:
- sheet pins VIN, VIN_RTN, ISENSE, ISENSE_REF, VC and VREF are not connected yet (input_protection and protection sheets);
- the +5 V and GND nets have no driving source yet (bias_supply sheet);
- the hierarchical labels ISENSE and ISENSE_REF have a single pin each (shunt sense pads).

There are no pin conflicts, no library or footprint issues, and no unannotated parts.

## Library

Parts that are not in the KiCad standard library have a project symbol in `hardware/kicad/lib/pi5_buck.kicad_sym`. Each symbol uses the manufacturer's pin numbering and points to a KiCad standard footprint:

| Symbol | Footprint | Pin mapping |
|---|---|---|
| TPS28225 | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | datasheet pinout, D package |
| BSC059N04LS6 | `Package_TO_SOT_SMD:TDSON-8-1` | S = 1, 2, 3; G = 4; D = 5 (exposed pad) |
| V10P45 | `Package_TO_SOT_SMD:TO-277A` | A = 1, 2; K = 3 (tab) |
| R_Shunt_WSK2512 | `Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm` | I1 = 1, E1 = 2, E2 = 3, I2 = 4 |
| TLV9062, TLV3202 | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | standard dual pinout (units A, B, power) |
| TL431LI | `Package_TO_SOT_SMD:SOT-23` | K = 1, REF = 2, A = 3 (DBZ, K-R-A) |

The footprints still have to be checked one by one against each datasheet's land pattern before the layout (for example the TDSON-8 FL variant of Q101 and the thickness option of the WSK2512 footprint).
