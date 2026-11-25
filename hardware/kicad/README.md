# KiCad project

KiCad 10 project for the converter. Open `analog-buck-pi5.kicad_pro`.

| File | Contents |
|---|---|
| `analog-buck-pi5.kicad_sch` | root sheet: one block per function, nets joined by labels |
| `input_protection.kicad_sch` | XT60, 10 A fuse, reverse-polarity PMOS, input TVS |
| `bias_supply.kicad_sch` | TPS7B6950 LDO, Vin → +5 V |
| `control.kicad_sch` | TL431 reference, soft-start, type III error amplifier, 100 kHz oscillator, duty clamp, PWM comparator |
| `gate_drive.kicad_sch` | TPS28225 driver on the 5 V rail, bootstrap capacitor, gate resistor |
| `power_stage.kicad_sch` | Q101, D101, L101, input/output capacitors, snubber, Kelvin shunt, TVS |
| `protection.kicad_sch` | current amplifier, latched OVP + second reference, SCR crowbar, latched current limit, fault LED |
| `output.kicad_sch` | USB-C receptacle, CC pull-ups, output LED, mounting holes |
| `analog-buck-pi5.kicad_pcb` | 4-layer board, 100 × 60 mm, routed, zones filled |
| `lib/pi5_buck.kicad_sym` | project symbols, manufacturer pin numbering, KiCad standard footprints |
| `sym-lib-table` | registers `lib/pi5_buck.kicad_sym` for this project |
| `analog-buck-pi5.kibot.yaml` | KiBot outputs (template, not run yet) |

Reference designators are numbered per sheet: 1xx power stage, 2xx gate drive, 3xx control, 4xx input protection, 5xx bias supply, 6xx protection, 7xx output.

Status (KiCad 10): ERC 0 errors / 0 warnings; *Update PCB from Schematic* 0 parity issues; DRC 0 errors, 0 unconnected, 3 silkscreen warnings. The board was generated with the KiCad 7 Python API, then updated to the KiCad 10 footprint library and saved by KiCad 10.

Design notes: [`../../docs/07_hardware_design.md`](../../docs/07_hardware_design.md) (schematic) and [`../../docs/08_pcb_design.md`](../../docs/08_pcb_design.md) (PCB). BOM: [`../bom/analog-buck-pi5_bom.csv`](../bom/analog-buck-pi5_bom.csv). Fabrication files: [`../fab/`](../fab/).
