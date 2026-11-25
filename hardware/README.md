# Hardware (KiCad)

Schematic and PCB for the analog buck converter. The circuit is validated in LTspice
(see `../simulation/`); the board has not been built yet.

- Schematic notes: [`../docs/07_hardware_design.md`](../docs/07_hardware_design.md)
- PCB notes: [`../docs/08_pcb_design.md`](../docs/08_pcb_design.md)

```
hardware/
  kicad/        KiCad 10 project: 8 schematic sheets + 4-layer board (see kicad/README.md)
  fab/          Gerbers + drill files (gerbers/ and analog-buck-pi5_gerbers.zip), pick-and-place CSV
  bom/          bill of materials with manufacturer part numbers (93 parts)
  tools/        scripts that generate the schematic and the board (see tools/README.md)
```

## Ordering a prototype

1. Open the project in KiCad 10, run *Update PCB from Schematic*, fill the zones (`B`) and run DRC.
2. Regenerate the Gerbers, drill files and position file from KiCad 10 (`File → Fabrication Outputs`). The files in `fab/` come from the KiCad 7 command-line tool.
3. Order: 4 layers, 1.6 mm, 1 oz outer copper, ENIG, any mask colour. Minimum track/space 0.15 mm, minimum drill 0.3 mm.
4. Parts are on the top side only. Check the footprints listed in `../docs/08_pcb_design.md` against their datasheets first.

## Bring-up order

1. Without Q101's gate driven (R202 not fitted): power from a current-limited bench supply at 7 V. Check +5 V, VREF 2.495 V, the 100 kHz triangle (1–4 V) and the PWM output.
2. Fit R202, keep the supply current-limited, load 0.5 A, check VOUT = 5.17 V and the SW node edges (snubber, ringing).
3. Step the load up to 5 A at 7 V and 26 V; measure efficiency and temperatures.
4. Test each protection on a dummy load, never with the Raspberry Pi 5 attached: OVP (raise VOUT through the feedback divider), current limit, reverse battery.
