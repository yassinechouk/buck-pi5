# KiCad project

KiCad 10 project for the converter. Open `analog-buck-pi5.kicad_pro`.

| File | Contents |
|---|---|
| `analog-buck-pi5.kicad_sch` | root sheet: one block per function |
| `power_stage.kicad_sch` | Q101, D101, L101, input/output capacitors, snubber, Kelvin shunt, TVS |
| `gate_drive.kicad_sch` | TPS28225 driver on the 5 V rail, bootstrap capacitor, gate resistor |
| `control.kicad_sch` | TL431 reference, soft-start, type III error amplifier, 100 kHz oscillator, duty clamp, PWM comparator |
| `lib/pi5_buck.kicad_sym` | project symbols, manufacturer pin numbering, KiCad standard footprints |
| `sym-lib-table` | registers `lib/pi5_buck.kicad_sym` for this project |
| `analog-buck-pi5.kibot.yaml` | KiBot outputs (template, not run yet) |

Reference designators are numbered per sheet: 1xx power stage, 2xx gate drive, 3xx control.

Design notes (part choices, calculations, differences from the simulation, ERC status): [`../../docs/07_hardware_design.md`](../../docs/07_hardware_design.md).
Schematic PDF: [`../../docs/hardware/schematic.pdf`](../../docs/hardware/schematic.pdf). BOM: [`../bom/analog-buck-pi5_bom.csv`](../bom/analog-buck-pi5_bom.csv).

The remaining ERC items are expected until the next sheets exist: sheet pins for the input, protection and bias blocks are not connected yet, and the +5 V / GND nets have no source yet.
