# 8. PCB design

This chapter explains how the board was laid out and why. The board file is
[`hardware/kicad/analog-buck-pi5.kicad_pcb`](../hardware/kicad/analog-buck-pi5.kicad_pcb); the fabrication files are in
[`hardware/fab/`](../hardware/fab/).

| Top | Bottom |
|---|---|
| ![Top](../images/pcb_top.png) | ![Bottom](../images/pcb_bottom.png) |

*Renders made from the Gerber layers (matte black mask, ENIG). Component bodies are not drawn.*

![3D view (KiCad 10)](../images/pcb_3d.png)

*KiCad 10 3D viewer. The XT60 has no 3D model in the KiCad library, so only its pads show.*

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
| Checks | KiCad 10: ERC 0 / 0, DRC 0 errors, 0 unconnected items, 0 schematic-parity issues. 3 silkscreen warnings remain (see *Checks*). |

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

The schematic and the layout were generated by scripts (design as code), which are not
published in this repository. The steps:

1. The KiCad 10 sheets are written from a text description of the circuit, together with
   a list of every part (footprint, value, MPN, symbol UUID) and every net. That list is
   [`simulation/ngspice/design.json`](../simulation/ngspice/design.json), which the
   board-level simulation also reads.
2. The footprints are placed, then the board outline, design rules, net classes, planes,
   power pours, stitching vias, the USB-C fan-out, and one fan-out via for every small pad
   of GND, VOUT and VIN_RTN are added. Each footprint is linked to its schematic symbol by
   UUID, so *Update PCB from Schematic* recognizes every part.
3. The remaining signal nets are routed by a small grid router written for this board:
   A* search on two layers, a 0.15 mm grid, and clearance checked with a distance
   transform of the copper of other nets. The power pours are a high-cost area for it,
   not a forbidden one: KiCad's zone fill later opens the pour around any track that has
   to cross it.
4. The GND fills and silkscreen references are added (small passives go to the Fab
   layer), the zones are filled and DRC is run.

Freerouting (the usual autorouter) could not be run in the environment used here, which
is why a small router was written instead. Hand routing in KiCad can replace step 3 at
any time: the hand-placed copper (pours, planes, fan-outs) is locked.

## Checks

| Check | Result | Tool |
|---|---|---|
| ERC | 0 errors, 0 warnings | KiCad 10 |
| Schematic parity (*Update PCB from Schematic*) | 0 issues | KiCad 10 |
| DRC: connectivity | 0 unconnected items | KiCad 10 |
| DRC: clearance, edge, holes, courtyards | 0 errors | KiCad 10 |
| DRC: silkscreen | 3 warnings: the two XT60 outline lines cross the board edge (by design, the connector overhangs), and the D402 / C102 outlines overlap | KiCad 10 |
| 3D viewer | no body collisions; USB-C mouth flush with the right edge | KiCad 10 |

The board was opened in KiCad 10 and checked in this order: ERC, *Update PCB from
Schematic* (F8), *Update Footprints from Library* (the footprints had been placed from
the KiCad 7 library; the KiCad 10 versions replace them), F8 again to restore the MPN
fields, zone fill (`B`), DRC, 3D viewer. The Gerbers, drill files, position file and
the schematic PDF/SVGs in this repository were then plotted from KiCad 10.

One real error was found this way: the KiCad 10 USB-C footprint names its four shield
pads `SH`, while the symbol pin was still `S1`. The parity check reported the shield as
unconnected, so the receptacle shell would have floated. The symbol pin is now `SH` and
the shield is on GND.

### Footprints checked against the datasheets

Pin order was checked for every three-terminal discrete part, against the
datasheet of the manufacturer named in the BOM where it could be read (otherwise
against a second manufacturer of the same JEDEC part, noted below). Land patterns were
compared where the datasheet gives its numbers as text.

| Part | What was checked | Source | Result |
|---|---|---|---|
| U303, U603 TL431LIBQDBZR | SOT-23 (DBZ) pin order | TI SLVSDQ6A, *Pin Functions*: CATHODE 1, REF 2, ANODE 3 (the TL432LI swaps 1 and 2) | matches (1 K, 2 REF, 3 A) |
| Q603 TN2010H-6G | D²PAK lead order | ST DocID030740, page 1 drawing: in the top view the left lead is labelled K, the right lead G, the tab A (label positions read from the PDF) | matches: pad 1 = GND (K), tab = VOUT (A), pad 3 = gate |
| Q101 BSC059N04LS6 | TDSON-8 FL pin order | Infineon datasheet Rev 2.0: S 1–3, G 4, D 5–8 + pad | matches |
| D101 V10P45 | TO-277A pins and land pattern | Vishay: K = large pad, anodes 1 and 2. Mounting pad layout 6.80 mm overall, K pad 4.80 × 4.72 mm min, anode pads 1.40 × 1.27 mm min | KiCad `TO-277A` uses exactly these numbers; pads 1–2 = GND (A), 3 = SW (K) |
| Q401 DMP4015SK3 | TO-252 pins | Diodes datasheet, top view: G and S leads, drain on the tab | matches the KiCad `TO-252-2` order (1 G, tab D, 3 S): G = gate net, D = fuse side, S = VIN |
| U501 TPS7B6950 | SOT-223 (DCY) pins | TI datasheet: IN 1, GND 2 + tab, OUT 3 | matches (pad 1 = VIN, 2 + tab = GND, 3 = +5V) |
| Q601, Q604 2N7002LT1G | SOT-23 pins | onsemi 2N7002L, style 21: 1 G, 2 S, 3 D | matches |
| Q602 MMBT3904LT1G | SOT-23 pins | onsemi MMBT3904LT1, style 6: 1 B, 2 E, 3 C | matches (C on VOUT, E to R609) |
| D401 BZX84C12-7-F | SOT-23 pins | Diodes' drawing is an image; onsemi BZX84C (style 8) and Nexperia BZX84: 1 A, 2 NC, 3 K | matches (K on VIN, A on the gate of Q401) |
| D604 BAT54C-7-F | SOT-23 pins | Diodes / Vishay: dual Schottky, common cathode on pin 3 | matches (anodes on OVP and OC, cathode to the LED) |
| R103 WSK2512 10 mΩ | body thickness option | Vishay WSK2512: T = 1.19 mm for 0.005–0.2 Ω | `…_T1.19mm` footprint is the right one |
| J401 XT60PW-M | pin 1 polarity | Amass part drawing: pin 1 = +, pin 2 = − | matches (pad 1 is the `+` net, pad 2 is VIN_RTN) |

Two land patterns could **not** be compared number by number, because both datasheets
draw their footprint dimensions as vector graphics with no text to extract:

- **Q101, TDSON-8 FL.** The board uses KiCad's `TDSON-8-1`, drawn after Infineon's
  PG-TDSON-8-1 (SuperSO8, 5.15 × 5.9 mm, 1.27 mm pitch). The BSC059N04LS6 is the same
  5 × 6 mm SuperSO8 body with the same pinout. Compare the source pads with the
  datasheet's *Outline Board pads (TDSON-8FL)* figure (page 10) before ordering.
- **Q603, D²PAK.** The board uses KiCad's `TO-263-2` (JEDEC TO-263AB): 5.08 mm lead
  pitch, 1.1 × 4.6 mm lead pads, 9.4 × 10.8 mm tab. The lead pitch matches the
  datasheet outline (e = 2.54 mm per lead position). Compare the pad sizes with
  *Figure 14, D²PAK recommended footprint* before ordering.

## Fabrication notes

- 4 layers, 1.6 mm FR-4, outer copper 1 oz, ENIG finish (fine-pitch USB-C pads), matte black mask, white silkscreen.
- Minimum track and space: 0.15 mm (design uses 0.2 / 0.25 mm). Minimum drill: 0.3 mm.
- Vias may be tented. No impedance control.
- Parts: top side only. The pick-and-place file is `hardware/fab/analog-buck-pi5_cpl.csv` (KiCad 10 position file, absolute coordinates in mm); the BOM is `hardware/bom/analog-buck-pi5_bom.csv`.
