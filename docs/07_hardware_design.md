# 7. Hardware design (KiCad)

This chapter turns the LTspice model into a schematic with real, orderable parts. It records why each part was chosen, the numbers that justify it, and every place where the hardware differs from the simulated circuit.

KiCad 10 project: [`hardware/kicad/`](../hardware/kicad/). The PDF [`docs/hardware/schematic.pdf`](hardware/schematic.pdf) and the `docs/hardware/sch_*.svg` images are plotted from KiCad 10 and show all eight sheets.
PCB: [08_pcb_design.md](08_pcb_design.md).
Bill of materials: [`hardware/bom/analog-buck-pi5_bom.csv`](../hardware/bom/analog-buck-pi5_bom.csv).

## Sheet structure

| Sheet | Contents | Status |
|---|---|---|
| root | One block per function; nets joined by labels on the sheet-pin stubs | done |
| `input_protection` | XT60 input, 10 A fuse, reverse-polarity PMOS + 12 V zener, input TVS | done |
| `bias_supply` | TPS7B6950 LDO: Vin → +5 V for the control, the protections and the driver | done |
| `control` | 2.495 V reference, soft-start, type III error amplifier, 100 kHz triangle oscillator, duty clamp, PWM comparator | done |
| `gate_drive` | TPS28225 driver on the 5 V rail, bootstrap capacitor, gate resistor | done |
| `power_stage` | Q101, D101, L101, input and output capacitors, snubber, shunt R103, output TVS | done |
| `protection` | Current-sense amplifier, latched OVP with its own reference, SCR crowbar, latched current limit, fault LED | done |
| `output` | USB-C receptacle (power source), CC pull-ups, output LED, mounting holes | done |

Reference designators are numbered per sheet: 1xx power stage, 2xx gate drive, 3xx control,
4xx input protection, 5xx bias supply, 6xx protection, 7xx output.

## Gate drive: one 5 V rail for the control and the driver

The IR2104 considered first needs a 10–20 V supply (UVLO 8.9 V typical). Deriving that from a 2S battery (7 V) would require a boost stage. The TPS28225 runs from **4.5–8 V (UVLO 3.5 V typical)**, so the same 5 V rail that already supplies the control circuitry also supplies the driver, and 2S support is kept without a boost.

| Item | Value | Reason |
|---|---|---|
| U201 | TPS28225D (SOIC-8) | 5 V supply, internal bootstrap diode, UGATE 2 A source / 2 A sink |
| C201 (bootstrap) | 220 nF X7R | Q101 needs 4.6 nC: droop ≈ 4.6 nC / 220 nF ≈ 21 mV per cycle |
| C202 (VDD) | 1 µF X7R | Datasheet range 0.22–4.7 µF |
| R202 (gate) | 22 Ω | Slows the turn-on edge. With 4.7 Ω the board simulation shows SW ringing to 41 V and BOOT to 46 V at 26 V input (3 nH hot loop); 22 Ω keeps BOOT below the 33 V absolute maximum for −0.3 % efficiency ([09_board_simulation.md](09_board_simulation.md)) |
| R201 (EN/PG) | 100 kΩ pull-up | Datasheet: ≥ 20 kΩ. The protections act on `VC`, not on EN/PG |
| LGATE | not connected | Asynchronous buck: no low-side MOSFET |

Points to watch:
- The power-stage input is rated **32 V − VDD (≈ 27 V)**, against Vin max = 26 V. At 26 V, BOOT sits at ≈ 30.9 V before any ringing, 2 V under its 33 V absolute maximum. The switch-node overshoot must stay small: short hot loop, R202 = 22 Ω, snubber R102/C107.
- The datasheet describes the device for complementary MOSFET pairs. Using UGATE only works in the board simulation: C201 is recharged through D101 every cycle, and stays above 4.75 V from 0.1 A (discontinuous mode) to 5 A ([09_board_simulation.md](09_board_simulation.md)).
- The gate sees ≈ 5 V, so Q101 must be **logic-level**, with R_DS(on) specified at V_GS = 4.5 V.

## Power stage

| Ref | Part | Key datasheet values | Check against the design |
|---|---|---|---|
| Q101 | Infineon BSC059N04LS6 (TDSON-8) | 40 V, R_DS(on) 8.4 mΩ max at 4.5 V, Q_G(0–4.5 V) 4.6 nC | 40 V ≥ 26 V + overshoot. Conduction ≈ 4.5² × 8.4 mΩ × 1.5 (hot) ≈ 0.26 W at 7 V / 5 A |
| D101 | Vishay V10P45 (TO-277A) | 45 V, 10 A, V_F 0.34 V typ at 5 A | Average current 3.95 A at 26 V: ≈ 1.3 W. Needs a copper area under the tab |
| L101 | Würth 74435583300 (WE-HCI 2212) | 33 µH, I_SAT 15 A, I_R 11.5 A, R_DC 13.2 mΩ | Peak 5.7 A in normal operation, 8.0 A current limit, 8.4 A on a short (board simulation): all below I_SAT. Copper loss ≈ 0.33 W |
| C101, C102 | Panasonic EEH-ZA1V101P | 100 µF 35 V hybrid, 27 mΩ, 2.3 A rms each | Input ripple current ≈ 2.5 A rms at D = 0.5: two in parallel (4.6 A) |
| C103–C105 | 4.7 µF 50 V X7R 1210 | — | Take the high-frequency part of the input current. Lose capacitance under 26 V of DC bias, so three are used |
| C106 | 100 nF 50 V X7R 0603 | — | Closest capacitor to the Q101 drain, smallest loop |
| C108, C109 | Panasonic 16SVPE470M | 470 µF 16 V polymer, 10 mΩ, 6.1 A rms each | 940 µF and 5 mΩ in total, as in the model (1000 µF, 5 mΩ) |
| C110, C111 | 22 µF 16 V X7R 1210 | — | Not in the model: high-frequency decoupling at the output |
| R103 | Vishay WSK2512R0100FEA | 10 mΩ 1 % 1 W, 4-terminal | ≈ 0.21 W at 7 V / 5 A. Kelvin pads E1/E2 go to the current-limit amplifier |
| R102 + C107 | 4.7 Ω 1206 + 1 nF C0G 100 V | — | Snubber from the model. R102 dissipates C·V²·f ≈ 68 mW at 26 V |
| D102 | Littelfuse SMBJ5.0A | V_RWM 5 V, V_BR 6.4 V min | Output TVS from the model |
| R101 | 10 kΩ gate–source | — | Keeps Q101 off while the driver is unpowered. Not in the model |

**Shunt position.** As in the LTspice model, R103 sits in the input return between `VIN_RTN` (battery −, input capacitors) and `GND`. It therefore carries the Q101 current pulses, which the latched current limit compares to 8.0 A (1.60 V at 0.20 V/A). A consequence for the layout: R103 is inside the hot loop (C103–C106 → Q101 → D101 → R103), so its footprint must be compact and low-inductance, and it must be the only link between `GND` and `VIN_RTN`.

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

Add the bias regulator: ≈ 0.1 W at 7 V and ≈ 0.32 W at 26 V. The efficiency at 26 V drops to ≈ 91 %.

## Control

| Function | Parts | Numbers |
|---|---|---|
| Reference | U303 TL431LIB (0.5 %), R301 1 kΩ | V_REF = 2.495 V, cathode current 2.5 mA (min 1 mA) |
| Setpoint | R303 107 kΩ / R304 100 kΩ, 0.1 % | V_OUT = 2.495 × (1 + 107/100) = **5.165 V** (model: 5.175 V with an ideal 2.5 V) |
| Soft-start | R302 100 kΩ, C301 22 nF | τ = 2.2 ms (unchanged) |
| Error amplifier | U301A TLV9062 (10 MHz, 6.5 V/µs, RRIO) | Type III values unchanged from the model (see [03_control_loop.md](03_control_loop.md)) |
| Oscillator | U302A TLV3202 (Schmitt), U301B TLV9062 (integrator) | Thresholds V_REF ± V_REF·R310/R311 = 1.0 / 4.0 V; f = 1 / (2.4 · R312 · C305) = 101 kHz |
| PWM comparator | U302B TLV3202 (40 ns, push-pull) | Delay 40 ns = 0.4 % of the period; output drives the TPS28225 PWM input directly |
| Duty clamp | R307 10 kΩ, D301 BAT54WS, R308 1.5 kΩ / R309 3.9 kΩ | V_C limited to ≈ 3.75–3.9 V (depends on the current in D301), so D ≤ ≈ 96 % |

**Why a duty clamp.** In the model the gate driver was ideal and could stay on at 100 % duty. A bootstrap driver cannot: C201 only recharges while D101 conducts. Clamping V_C below the top of the triangle (4 V) guarantees a short off-time every cycle. At Vin = 7 V and 5 A the loop needs D ≈ 0.78.

**Why R309 went from 3.3 kΩ to 3.9 kΩ.** The board simulation showed that the first clamp (R309 = 3.3 kΩ, D ≤ 87–91 %) was too low: during the 0.5 → 5 A step at 7 V the loop sat on the clamp for ≈ 180 µs, the inductor current overshot to 8.0 A and the latched current limit tripped. With 3.9 kΩ the clamp only acts below ≈ 6 V input, and the off-time (≥ 0.35 µs) still recharges C201 ([09_board_simulation.md](09_board_simulation.md)).

**Why R307 is 10 kΩ.** The model already separates the op-amp output from `vc` with R12 = 1 kΩ, so that the 2N7002 of the OVP and of the current limit can pull `vc` to 0 V without shorting the op-amp. R307 is that same resistor, raised to 10 kΩ: a pull-down then draws 0.5 mA instead of 5 mA from the TLV9062, and the duty clamp (D301, R308/R309) sees a higher source impedance.

## Input protection

| Ref | Part | Numbers |
|---|---|---|
| J401 | AMASS XT60PW-M (right angle) | 30 A contacts, keyed: a reversed plug cannot be inserted, Q401 covers miswired leads |
| F401 | Littelfuse 0453010.MR (NANO2, very fast) | 10 A, 125 V, 5.6 mΩ, melting I²t 26 A²s. First part in the path: it opens on a shorted Q101 (through the crowbar) or a reversed battery (through D402) |
| Q401 | Diodes DMP4015SK3 (−40 V PMOS, DPAK) | 11 mΩ at −10 V, 15 mΩ at −4.5 V: 0.2 W at 4 A input. Drain on the battery side, so the body diode points to the load |
| D401 + R401 | BZX84C12 + 47 kΩ | V_GS held at −12 V when Vin = 26 V (V_GS max ±25 V); 0.3 mA in the zener |
| D402 | SMBJ28A | Absorbs hot-plug ringing. The real damping comes from C101/C102 (hybrid polymer, 27 mΩ ESR): ceramics alone could ring to 2 × Vin |

## Bias supply

| Ref | Part | Numbers |
|---|---|---|
| U501 | TI TPS7B6950 (SOT-223) | 4–40 V in (45 V transient), 150 mA, 15 µA IQ, dropout 450 mV at 100 mA: the 5 V rail holds down to Vin ≈ 5.5 V, below the 2S minimum |
| C501–C504 | 1 µF 50 V + 100 nF in, 10 µF 16 V + 100 nF out | Datasheet: 2.2–100 µF ceramic at the output |

Load ≈ 15 mA (driver 0.5 mA, two TL431 at 2.5 mA, op-amps, comparators, LEDs): 0.32 W in U501 at 26 V. That loss adds ≈ 1.2 % to the efficiency figure at 26 V.

## Protection

The circuit is the one simulated in [04_protections.md](04_protections.md), with real parts:

| Function | Parts | Numbers |
|---|---|---|
| Current amplifier | U601A TLV9062, R601 1 kΩ, C601 150 pF, R602 10 kΩ, R603 220 kΩ | Inverting gain 220k / (1k + 10k) = 20 → 0.20 V/A on the 10 mΩ shunt; 150 ns filter. In+ goes to the Kelvin pad E2 (ISENSE_REF), not to GND |
| Current limit | U602B TLV3202, R611 5.62 kΩ / R612 10 kΩ (1.60 V from VREF), latch D603 + R614 | Trips at 8.0 A peak; latched until the battery is removed. Raised from 7.5 A after the board simulation: the 7 V load step reaches 7.5 A |
| OVP | U602A TLV3202, R605 124 kΩ / R606 100 kΩ, C602 470 pF, latch D601 + R607, clamp D602 | Trips at 2.495 × 2.24 = 5.59 V |
| OVP reference | U603 TL431 + R604 | Separate from the regulation reference U303, so one failed reference cannot also blind the OVP |
| Stop switching | Q601, Q604 2N7002 on `VC` | Pull `VC` to 0 V through R307: the PWM output stays low |
| Crowbar | Q603 ST TN2010H-6G (20 A SCR, D²PAK), Q602 MMBT3904, R608–R610 | See the deviation below |
| Fault LED | D604 BAT54C (OR of OVP and OC), R615, D605 red | Shows which board latched off |

**Deviation: crowbar gate drive.** The model drives the SCR gate from the comparator through a 2.7 V zener. With real parts that has no margin: the TLV3202 sources 15 mA minimum (short-circuit current), and the TN2010H needs up to 10 mA at up to 1.3 V. The hardware uses an emitter follower (Q602) whose collector sits on VOUT itself, so the gate current (≈ 100 mA through R609 = 27 Ω) comes from the output that has to be shorted. F401's melting I²t (26 A²s) is far below the SCR rating (162 A²s), so the SCR survives until the fuse opens.

## Output

| Ref | Part | Numbers |
|---|---|---|
| J701 | Amphenol 12401610E4#2A USB-C receptacle | 5 A on VBUS (4 pins) |
| R701, R702 | 10 kΩ CC1/CC2 to VBUS | Advertise a 3.0 A Type-C source. There is no USB-PD |
| D701 + R703 | Green LED, 2.2 kΩ | 1.4 mA |
| H1–H4 | M2.5 plated holes | Raspberry Pi 5 pattern, tied to GND |

The Pi 5 asks for 5 A through USB-PD. With a 3 A Type-C advertisement it limits its USB ports to 600 mA. `usb_max_current_enable=1` in `config.txt` lifts that limit: this supply is sized for 5 A. VBUS is always on, whereas a compliant Type-C source would keep it off until a sink is attached. That is a known limitation, documented in [06_limitations.md](06_limitations.md).

## Differences from the simulated circuit

| Change | Reason | Action |
|---|---|---|
| Ideal driver B1 → TPS28225 on 5 V, gate ≈ 5 V | Real part, keeps 2S support | Simulated on the board netlist: V_GS 4.76–4.90 V, bootstrap OK from 0.1 to 5 A |
| Duty clamp D301/R308/R309 and isolation resistor R307 | Bootstrap refresh, protections pulling `VC` | Simulated: the first clamp tripped the current limit at 7 V, so R309 = 3.9 kΩ and the limit is 8.0 A |
| V_REF 2.5 V → 2.495 V (TL431) | Real reference | V_OUT 5.165 V instead of 5.175 V |
| Ideal triangle → oscillator U302A + U301B | Real circuit | Simulated: 0.97–4.02 V, 99.0 kHz |
| R101 gate pull-down, C110/C111 output ceramics | Good practice | Negligible effect on the loop, to confirm |
| R12 1 kΩ → R307 10 kΩ | Lighter load on the op-amp when a protection latches | Simulated: the protections still pull `VC` to 0 V within 1 µs |
| Crowbar gate: zener drive → emitter follower Q602 from VOUT | Comparator drive too weak for the SCR in the worst case | Simulated: Q603 fires 52 µs after a Q101 short, VOUT ≤ 6.1 V, fuse opens in 0.78 ms. Any OVP trip now fires the SCR |
| Separate reference U603 for the OVP | Real part (the model used a second ideal source) | none |

## ERC status

KiCad 10 ERC: **0 errors, 0 warnings** on all eight sheets. Only the four tests KiCad ignores by default are skipped. PWR_FLAGs mark VIN (from the battery) and GND (fed through R103); +5 V is driven by the LDO output.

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
| DMP4015SK3 | `Package_TO_SOT_SMD:TO-252-2` | G = 1, D = 2 (tab), S = 3 |
| TPS7B6950 | `Package_TO_SOT_SMD:SOT-223-3_TabPin2` | IN = 1, GND = 2 + tab, OUT = 3 |
| TN2010H-6G | `Package_TO_SOT_SMD:TO-263-2` | K = 1, A = 2 (tab), G = 3 (to confirm against the ST drawing) |
| BZX84C12, MMBT3904, 2N7002, BAT54C | `Package_TO_SOT_SMD:SOT-23` | standard SOT-23 pinouts (see each symbol's description) |
| XT60PW-M, USB_C_12401610E4, Fuse_0453010 | AMASS, Amphenol and Littelfuse footprints of the KiCad library | pad 1 = + on the XT60 |

The footprints still have to be checked one by one against each datasheet's land pattern before the layout (for example the TDSON-8 FL variant of Q101 and the thickness option of the WSK2512 footprint).
