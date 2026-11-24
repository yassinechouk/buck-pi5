# Hardware (KiCad)

Schematic and PCB for the analog buck converter. Status: KiCad project
created, gate-drive sheet done; the other sheets are next. The circuit itself
is validated in LTspice only (see `../simulation/`).

## Layout

```
hardware/
  README.md                      this file
  kicad/
    analog-buck-pi5.kicad_pro    project
    analog-buck-pi5.kicad_sch    root sheet + one sub-sheet per block
    gate_drive.kicad_sch         gate driver (done)
    power_stage.kicad_sch        power stage (empty, next)
    analog-buck-pi5.kicad_pcb    board (empty)
    lib/pi5_buck.kicad_sym       project symbols (TPS28225)
    sym-lib-table                registers the project symbol library
    analog-buck-pi5.kibot.yaml   ERC/DRC and output generation (template, not run yet)
    .gitignore                   KiCad backups, caches and generated outputs
```

## Planned schematic sheets

One sheet per block, so each can be reviewed on its own:

| Sheet | Contents |
|---|---|
| `input_protection` | fuse, reverse-polarity PMOS (M2 + Zener) |
| `bias_supply` | linear regulator Vin → +5V, shared by the control circuitry and the gate driver |
| `gate_drive` | TPS28225 (internal bootstrap diode), bootstrap capacitor, gate resistor, EN/PG pull-up |
| `power_stage` | M1, D1, L1, C1, C2, current shunt |
| `control` | reference, triangle oscillator, error amplifier, comparator, soft-start |
| `protection` | latched OVP, SCR crowbar, latched current limit |
| `output` | USB-C source connector |

## Tools

| Tool | Purpose | Where |
|---|---|---|
| KiCad (symbol/footprint libraries) | draw the design | kicad.org |
| KiBot | scripted ERC/DRC, BOM, Gerbers, docs; can also run in CI | `pip install kibot` or its GitHub Action |
| InteractiveHtmlBom | interactive BOM page for hand assembly | KiCad Plugin and Content Manager, or GitHub |
| PcbDraw | 2D board images for the README | `pip install pcbdraw` |
| KiKit | panelization (only if ordering several boards) | `pip install kikit` |

Install the KiCad plugins from inside KiCad: `Tools > Plugin and Content
Manager`, then search for the name. If a plugin is not listed there, install
it from its GitHub page. KiBot calls InteractiveHtmlBom and PcbDraw itself,
so they must be installed where KiBot runs.

## Working order

1. Create the project and the sheets above; place symbols and wire them.
2. Assign a footprint to every symbol. Fix part numbers in the BOM first.
3. ERC clean (zero errors) before moving to the board.
4. Layout: smallest possible Vin - M1 - D1 - C2 loop, solid ground plane,
   Kelvin connection on the shunt, analog section away from the switch node.
5. DRC clean, then run KiBot, then check the outputs by eye in a Gerber viewer.
6. Commit the KiCad files.

## Generated outputs

`fabrication/` and `output/` are ignored by git. Commit only what you want to
show in the README (for example the board render and the schematic PDF under
`docs/hardware/`).
