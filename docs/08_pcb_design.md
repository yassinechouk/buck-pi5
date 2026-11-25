# 8. PCB design

This chapter explains how the board was laid out and why. The board file is
[`hardware/kicad/analog-buck-pi5.kicad_pcb`](../hardware/kicad/analog-buck-pi5.kicad_pcb); the fabrication files are in
[`hardware/fab/`](../hardware/fab/).

| Top | Bottom |
|---|---|
| ![Top](../images/pcb_top.png) | ![Bottom](../images/pcb_bottom.png) |

*Renders made from the Gerber layers (matte black mask, ENIG). Component bodies are not drawn.*

## Board summary

| Item | Value |
|---|---|
| Size | 100 × 60 mm, 3 mm corner radius |
| Layers | 4: F.Cu signal + power pours / In1 GND plane / In2 split plane (VIN_RTN, VOUT) / B.Cu GND pour + short jumpers |
| Mounting | 4 × M2.5 plated holes on the Raspberry Pi 5 pattern (58 × 49 mm), tied to GND |
| Connectors | XT60PW-M battery input and USB-C output, both on the right edge |
| Parts | 103 footprints, all on the top side (single-sided assembly) |
| Copper | 398 track segments (652 mm on top, 193 mm on bottom), 190 vias, 14 zones |
| Rules | 0.2 mm clearance, 0.25 mm minimum signal track, 0.6 / 0.3 mm vias (0.8 / 0.4 mm in the pours) |
| Checks | DRC: 0 unconnected items, 0 clearance errors. Remaining warnings are silkscreen lines of library footprints (the XT60 outline crosses the board edge by design). |

The board is larger than the Raspberry Pi 5 (85 × 56 mm) on purpose. At the Pi's
size, the parts filled about 70 % of the area (the 22 × 22 mm inductor, two 10 mm
polymer capacitors and the D²PAK crowbar SCR are big). That left no room for a short
hot loop or for clean routing. The holes keep the Pi 5 pattern, so the board can sit
under the Pi on standoffs (≥ 15 mm: L101 and the polymer capacitors are 12.6 mm tall).

## Floor plan

```
 x=0                      x=38                 x=64                     x=100
 +------------------------+--------------------+------------------------+
 | CONTROL                | HOT LOOP           | INPUT                  |
 | U301 U302 U303         | C103-C106 Q101     | F401 Q401 D401 D402    |  XT60
 | PROTECTION             | D101 R103 shunt    | C101 C102 (bulk)       |  (right edge)
 | U601 U602 U603         | U201 driver        |                        |
 +------------------------+--------------------+------------------------+
 | BIAS U501 (LDO)        | L101 33 uH         | OUTPUT                 |  USB-C
 | CROWBAR Q602 Q603      | (SW pad on top,    | C108 C109 C110 C111    |  (right edge)
 |                        |  VOUT pad below)   | D102 R701 R702 D701    |
 +------------------------+--------------------+------------------------+
```

Power flows from the right edge (battery) through the middle (switching) and back to
the right edge (USB-C). The quiet analog circuits sit on the left, as far as possible
from the switch node. Both connectors are on the same edge, so one side of the board
carries all the cables.

## Stackup and planes

| Layer | Use |
|---|---|
| F.Cu (1 oz) | All parts. Power pours: battery +, fuse-to-PMOS, VIN, SW, VOUT, the VIN_RTN and GND pockets of the hot loop. Signal tracks. GND fill everywhere else. |
| In1.Cu | Solid GND plane. It is the reference plane for every top-layer signal. |
| In2.Cu | Split plane. **VIN_RTN** under the input and the hot loop (from the XT60 negative pin to the input capacitors and the shunt). **VOUT** under the rest of the board (inductor, output capacitors, USB-C, crowbar, and the feedback, OVP and USB-C CC resistors). |
| B.Cu (1 oz) | GND pour with a few short jumpers. A VIN pour sits under the top VIN pour and doubles its copper. |

**Why VIN_RTN gets its own plane.** The shunt R103 measures the input current, so it is
the only link between the battery negative (VIN_RTN) and the circuit ground (GND), as in
the LTspice model. Every input-side return must reach the shunt without touching GND.
A dedicated plane does that without long top-layer copper.

**Why VOUT is a plane.** The 5 A output current goes from the inductor to the USB-C
connector, and VOUT also feeds small loads all over the board: the feedback divider, the
OVP divider, the SCR anode, the CC pull-ups and the LED. A plane under that area gives
every one of them a short via instead of a long track.

## Hot loop

The fast-switching loop is C103–C106 → Q101 → (SW) → D101 → GND pocket → R103 → VIN_RTN
pocket → C103–C106. Its parts are packed into about 16 × 16 mm:

- C103–C105 (4.7 µF 1210) sit in a column. Their + pads touch the VIN pour and their − pads touch the VIN_RTN pocket.
- Q101's drain pad sits in the VIN pour. Its source pins face down into the SW pour, next to D101's cathode tab and the inductor's SW pad.
- D101's anodes and the shunt's I2 pad share the GND pocket (6 stitching vias to In1).
- The shunt's I1 pad and the capacitors' − pads share the VIN_RTN pocket (8 vias to In2).

The loop is larger than the usual target (about 1.5 cm² against < 1 cm²), because the
shunt has to sit inside it. That cost comes from measuring the current in the input
return, as in the model. A later revision could measure it at the high side instead.

The SW node is a top-layer pour only, kept small (about 2 cm² including the inductor
pad). Directly below it, In1 is a solid GND plane that shields the inner and bottom layers.

## Kelvin current sensing

R103 is a 4-terminal shunt. The current flows through its I1/I2 pads. The sense pads
E1/E2 carry no current and connect only to the current amplifier U601, which is placed
right next to the hot loop. The two sense tracks start at the shunt's own pads, so the
voltage drop in the power copper does not enter the measurement.

## Current capacity

| Path | Copper | Comment |
|---|---|---|
| Battery + → F401 → Q401 | Top pours ≥ 5 mm wide | ≤ 4 A at 7 V input |
| VIN (Q401 → C101/C102 → Q101) | Top pour + bottom pour | ≤ 4 A DC + ripple |
| VIN_RTN | Top strip at the bulk capacitors + In2 plane + vias | ≤ 4 A |
| VOUT (L101 → USB-C) | Top band 5–9 mm wide + In2 plane + about 30 vias | 5 A. The narrowest point is around hole H4 (about 5 mm of top copper plus the plane). |
| USB-C VBUS | 4 pins (5 A rated). A-row pins feed the top band; B-row pins feed In2 through vias under the connector body. | |
| Crowbar (Q603) | Tab on the VOUT band + 8 vias to In2 | Only carries current during a fault, until F401 opens. |

Assumed copper: 1 oz on the outer layers and 0.5 oz on the inner layers (the usual
4-layer default). Choose 1 oz inner copper when ordering if it is offered at no extra cost.

## Thermal

The main heat sources are D101 (≈ 1.3 W at 26 V / 5 A), L101 (≈ 0.3 W), Q101
(≈ 0.3 W) and U501 (≈ 0.3 W at 26 V). D101's cathode tab sits in the SW pour and its
anodes in the stitched GND pocket. Q101's drain pad sits in the VIN pour, which is
stitched to the bottom VIN pour. U501's tab is GND, and its fanout vias reach the In1
plane. These choices have **not** been checked with a thermal simulation or on a real
board. The first prototype should be checked with a thermal camera at 26 V / 5 A.

## How the board was made

The layout is reproducible: the scripts in [`hardware/tools/`](../hardware/tools/)
generate it from the schematic.

1. `schematic/build.py` generates the KiCad 10 sheets and `design.json`, which lists every part (footprint, value, MPN, symbol UUID) and every net.
2. `pcb/build_pcb.py` places the footprints from `pcb/place.py`, then adds the board outline, design rules, net classes, planes, power pours, stitching vias, the USB-C fan-out, and one fan-out via for every small pad of GND, VOUT and VIN_RTN. Each footprint is linked to its schematic symbol by UUID, so *Update PCB from Schematic* recognizes every part.
3. `pcb/router.py` routes the remaining signal nets. It is a small grid router written for this board: A* search on two layers, a 0.15 mm grid, and clearance checked with a distance transform of the copper of other nets. The power pours are a high-cost area for it, not a forbidden one: KiCad's zone fill later opens the pour around any track that has to cross it.
4. `pcb/finalize.py` adds the GND fills, places the silkscreen references (small passives go to the Fab layer, the rest are placed clear of the pads), fills the zones and writes a DRC report. `pcb/drc.py` applies the net-class patterns and runs DRC again.

Freerouting (the usual autorouter) could not be run in the environment used here, which
is why a small router was written instead. Hand routing in KiCad or Freerouting can
replace step 3 at any time: the hand-placed copper (pours, planes, fan-outs) is locked.

## Checks

| Check | Result | Tool |
|---|---|---|
| ERC | 0 errors, 0 warnings | KiCad 10 |
| DRC: connectivity | 0 unconnected items | KiCad 7 engine (pcbnew Python API) |
| DRC: clearance, edge, holes, courtyards | 0 errors | same |
| DRC: silkscreen | 3 warnings: footprint outlines (XT60 over the edge, D402/C102 outline overlap) | same |

**To do in KiCad 10 before ordering:**
1. Open the board and run *Tools → Update PCB from Schematic*. KiCad 10 may rename unnamed nets (for example `Net-(D401-Pad1)` → `Net-(D401-A)`). That changes no connection.
2. Fill the zones (`B`), run DRC, open the 3D viewer, then regenerate the Gerbers, drill files and position file from KiCad 10. The files in `hardware/fab/` come from the KiCad 7 command-line tool.
3. Check each footprint against its datasheet land pattern: TDSON-8 FL (Q101), WSK2512 thickness option (R103), D²PAK pinout of the SCR (1 = K, tab = A, 3 = G), XT60PW-M and the USB-C board-edge position.

## Fabrication notes

- 4 layers, 1.6 mm FR-4, outer copper 1 oz, ENIG finish (fine-pitch USB-C pads), matte black mask, white silkscreen.
- Minimum track and space: 0.15 mm (design uses 0.2 / 0.25 mm). Minimum drill: 0.3 mm.
- Vias may be tented. No impedance control.
- Parts: top side only. The pick-and-place file is `hardware/fab/analog-buck-pi5_cpl.csv`; the BOM is `hardware/bom/analog-buck-pi5_bom.csv`.
