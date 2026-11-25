# Analog 5 A buck converter for the Raspberry Pi 5

A **100 kHz asynchronous buck converter** built entirely from **analog** circuitry, with no microcontroller and no controller IC. It supplies **5.17 V / 5 A** to a Raspberry Pi 5 from a **2S to 6S LiPo battery (7–26 V)**.

The design is **validated in simulation (LTspice)**. Regulation, the four protections and every fault case each have their own testbench. The **KiCad 10 schematic (8 sheets, ERC clean) and a 4-layer PCB (DRC clean, Gerbers ready)** are done; the board has not been built yet.

![PCB top](images/pcb_top.png)

> Goal: learn power electronics end to end, from sizing the power stage to loop compensation and load protection.
> Design priority: **the Pi 5 must never see an overvoltage**, whatever the failure.

---

## Specifications

| Parameter | Value |
|---|---|
| Input voltage | 7 – 26 V (2S to 6S LiPo) |
| Output voltage | 5.17 V (2.5 V × (1 + 107k/100k)) |
| Output current | 5 A continuous |
| Switching frequency | 100 kHz |
| Topology | Asynchronous buck: high-side NMOS + Schottky diode |
| Control | Analog PWM: triangle + type III error amplifier + comparator |
| Output ripple | 10.7 mV peak-to-peak (25 V, 0.5 A) |
| 0.5 → 5 A load step | dips to 4.94 V, 5.41 V peak on release (worst case, Vin = 7 V) |
| Soft-start | ≈ 10 ms (R4/C4, τ = 2.2 ms) |
| Protections | Fuse (I²t model), reverse polarity, latched OVP, SCR crowbar, latched current limit |
| Board | 100 × 60 mm, 4 layers, XT60 in / USB-C out, Raspberry Pi 5 hole pattern |

## Architecture

```mermaid
flowchart LR
    BAT["LiPo 2S–6S<br/>7–26 V"] --> F["Fuse S1<br/>(I²t model)"]
    F --> RP["Reverse polarity<br/>PMOS M2 + 12 V Zener"]
    RP --> PS["Power stage<br/>M1 + D1 + L1 33 µH + C1 1000 µF"]
    PS --> OUT["5.17 V / 5 A output<br/>→ Raspberry Pi 5 (USB-C)"]

    OUT -- "R2/R3" --> EA["Error amplifier U1<br/>type III, vref 2.5 V"]
    EA -- "vc" --> PWM["PWM comparator<br/>(1–4 V triangle)"]
    PWM --> PS

    OUT -- "R10/R9" --> OVP["OVP 5.6 V<br/>latch R11/D2"]
    OVP -- "U4: pulls vc to 0" --> EA
    OVP -- "ovp > 3.4 V" --> CB["SCR crowbar<br/>Q1/Q2 + Zener D6"]
    CB -- "shorts the output<br/>→ fuse blows" --> F

    PS -- "10 mΩ shunt rs" --> CS["Current sensing<br/>filter + U5 (0.2 V/A)"]
    CS --> OC["7.5 A limit<br/>U6 + latch R17/D5"]
    OC -- "U7: pulls vc to 0" --> EA
```

A block-by-block description is in [`docs/`](docs/).

## Simulation results

### Nominal operation
![Nominal operation](images/tb_normal.png)

### 5 A full load at 7 V and 25 V
![Full load](images/tb_full_load.png)

### 0.5 ↔ 5 A load step
![Load step](images/tb_load_step.png)

### Output short circuit
The current limit latches the converter off ≈ 13 µs after the short. The fuse stays intact.
![Output short](images/tb_output_short.png)

### Fault: MOSFET M1 shorted
The output rises toward Vin. The OVP latches, then the crowbar shorts the output (335 A peak) and the fuse opens ≈ 0.3 ms after the fault. The output never exceeds 6.2 V.
![M1 shorted](images/tb_m1_short.png)

### Fault: drifted reference (vref = 3 V)
![Drifted reference](images/tb_fault_vref.png)

## Verification summary

| # | Case | Testbench | Expected | Simulated |
|---|---|---|---|---|
| 1 | Nominal, 25 V, 0.5 A + 2 A step | `tb_normal` | Regulated Vout, low ripple | 5.173 V, 10.7 mV p-p ✅ |
| 2 | 5 A full load, Vin 7 / 25 V | `tb_full_load` | Current limit does not trip | V(iamp) peak 1.07 / 1.11 V < 1.50 V ✅ |
| 3 | 0.5 ↔ 5 A step, Vin 7 / 25 V | `tb_load_step` | Vout within ±10 %, no false trip | 4.94 – 5.41 V; iamp peak 1.40 V (100 mV margin) ✅ |
| 4 | Output short (0.1 Ω) | `tb_output_short` | Latch-off, fuse intact | oc latched, I(L1) peak 8.8 A, fuse intact ✅ |
| 5 | M1 shorted | `tb_m1_short` | Vout bounded, fuse open | Vout max 6.2 V, crowbar 335 A, fuse open ✅ |
| 6 | vref at 3 V | `tb_fault_vref` | OVP + crowbar before 6 V | Shutdown at 5.58 V during start-up ✅ |
| 7 | Battery connected backwards | (main schematic, negative V1) | No reverse current | M2 blocks ✅ |

Method and conditions for each test: [`docs/05_verification.md`](docs/05_verification.md).

## Hardware (KiCad)

The validated circuit is captured in KiCad 10 with real, orderable parts (93 parts, BOM with manufacturer part numbers), then laid out on a 4-layer board.

| Schematic | PCB |
|---|---|
| 8 hierarchical sheets: input protection, bias supply, control, gate drive, power stage, protection, output | 100 × 60 mm, 4 layers, all parts on top, M2.5 holes on the Raspberry Pi 5 pattern |
| ERC: 0 errors, 0 warnings (KiCad 10) | DRC: 0 unconnected, 0 clearance errors |
| Part choices and every deviation from the model: [`docs/07_hardware_design.md`](docs/07_hardware_design.md) | Floor plan, planes, hot loop, Kelvin sensing, current capacity: [`docs/08_pcb_design.md`](docs/08_pcb_design.md) |

| Block | Main parts |
|---|---|
| Input | XT60, 10 A NANO2 fuse, DMP4015SK3 reverse-polarity PMOS, SMBJ28A |
| Bias | TPS7B6950 LDO (4–40 V in), one 5 V rail for control, protection and driver |
| Power stage | Infineon BSC059N04LS6 (40 V, 8.4 mΩ at 4.5 V), Vishay V10P45 Schottky, Würth 33 µH / 15 A, 2 × 470 µF polymer, 10 mΩ Kelvin shunt |
| Gate drive | TI TPS28225 on the 5 V rail (keeps 2S batteries without a boost stage) |
| Control | TL431LI reference, TLV9062 (error amplifier + integrator), TLV3202 (oscillator + PWM), duty clamp at ≈ 93 % |
| Protection | TLV9062 current amplifier (0.20 V/A), TLV3202 latched OVP (5.59 V) and current limit (7.5 A), second TL431, TN2010H SCR crowbar |
| Output | USB-C receptacle (5 A), 3 A Type-C advertisement |

| Top | Bottom |
|---|---|
| ![Top](images/pcb_top.png) | ![Bottom](images/pcb_bottom.png) |

Both the schematic and the layout are generated by scripts in [`hardware/tools/`](hardware/tools/) (design as code), so every placement and pour can be reviewed and rebuilt.

![3D view](images/pcb_3d.png)

![Power stage](docs/hardware/sch_power_stage.svg)

## Repository layout

```
├── README.md
├── docs/
│   ├── 01_architecture.md       overview, design choices
│   ├── 02_power_stage.md        L, C, MOSFET and diode sizing
│   ├── 03_control_loop.md       analog PWM, type III compensation, soft-start
│   ├── 04_protections.md        fuse, reverse polarity, OVP, crowbar, current limit
│   ├── 05_verification.md       testbenches and results
│   ├── 06_limitations.md        known limitations and next steps
│   ├── 07_hardware_design.md    KiCad schematic: part choices, calculations, deviations from the model
│   ├── 08_pcb_design.md         PCB: floor plan, stackup, hot loop, current capacity, checks
│   └── hardware/                schematic PDF, sheet images, PCB layer plots
├── simulation/
│   ├── ltspice/
│   │   ├── buck_main.asc        full schematic
│   │   └── tb_*.asc             one testbench per case
│   └── scripts/
│       ├── raw2npz.py           LTspice .raw → .npz
│       └── plots.py             generates the figures in images/
├── images/                      README figures
└── hardware/
    ├── kicad/                   KiCad 10 project: 8 schematic sheets + 4-layer board
    ├── fab/                     Gerbers, drill files (zip) and pick-and-place
    ├── bom/                     bill of materials (CSV)
    └── tools/                   scripts that generate the schematic and the board
```

## Reproducing the results

1. Open any `simulation/ltspice/tb_*.asc` in **LTspice 24+** and run it. The parameters (`Vin`, `Rload`, `Istep`, `.tran`) are grouped in the "Simulation (edit here)" block.
2. Optional, to regenerate the figures (Python 3 + numpy + matplotlib):
   ```bash
   python simulation/scripts/raw2npz.py simulation/ltspice/*.raw
   python simulation/scripts/plots.py
   ```

The models come from the standard LTspice library (`UniversalOpAmp2`, Toshiba `TBAT54`, `T2N7002AK`), plus `.model` statements defined in the schematic.

## Known limitations

The circuit is validated **in simulation only**. The main idealizations:
- ideal gate drive (behavioral source B1): the hardware uses a TPS28225 bootstrap driver, not simulated yet;
- ideal `vcc`, `vref` and triangle sources;
- no UVLO (a deliberate choice: the priority is protecting the Pi 5, not the battery).

Details and next steps: [`docs/06_limitations.md`](docs/06_limitations.md).

## Roadmap

- [x] KiCad schematic: all 8 sheets, ERC clean
- [x] PCB layout: 4 layers, hot loop, Kelvin shunt, split VIN_RTN / VOUT plane, DRC clean
- [x] Fabrication files (Gerbers, drill, pick-and-place, BOM)
- [x] KiCad 10 check: update from schematic (0 parity issues), DRC (0 errors), 3D view, Gerbers re-plotted from KiCad 10
- [ ] Compare the remaining footprints with their datasheet drawings (SCR D²PAK, TDSON-8 FL source pads, TO-277A, small SOT-23 parts)
- [ ] Re-simulate with the real driver, the duty clamp, the real oscillator and the new crowbar drive
- [ ] Order and build the first prototype, then measure: regulation, ripple, load steps, efficiency, temperatures, every protection

## License

[MIT](LICENSE)
