# KiCad project

KiCad 10 project for the converter. Open `analog-buck-pi5.kicad_pro`.

| File | Contents |
|---|---|
| `analog-buck-pi5.kicad_sch` | root sheet: one block per sub-sheet |
| `gate_drive.kicad_sch` | TPS28225 driver on the 5 V rail, bootstrap capacitor, gate resistor (done) |
| `power_stage.kicad_sch` | M1, D1, L1, capacitors, shunt (empty, next) |
| `lib/pi5_buck.kicad_sym` | project symbols (TPS28225, not in the KiCad library) |
| `sym-lib-table` | registers `lib/pi5_buck.kicad_sym` for this project |
| `analog-buck-pi5.kibot.yaml` | KiBot outputs (template, not run yet) |

Overall plan, sheet list and working order: [`../README.md`](../README.md).

Current ERC errors are expected until the other sheets exist: the root-sheet pins (PWM, GATE, SW) are not connected yet, and the 5 V rail has no source yet.
