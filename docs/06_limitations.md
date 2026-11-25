# 6. Known limitations and next steps

This project is validated **in simulation only**. Here is what separates the LTspice model from a real build. Most of these idealizations are removed in the board-level simulation ([09_board_simulation.md](09_board_simulation.md)), which runs the KiCad netlist with models of the real parts; its own limits are listed at the end of that chapter.

## Model idealizations

| Element | In simulation | In reality |
|---|---|---|
| Gate drive | Ideal source B1, near-instant edges | TPS28225 bootstrap driver on the 5 V rail: rise time, bootstrap capacitor, upper-only operation |
| `vcc` (5 V) | Ideal source | Must be generated on the board from Vin (regulator) |
| `vref`, `vref1` (2.5 V) | Ideal sources | Precision reference (e.g. TL431): its drift shows up directly on Vout |
| 1–4 V triangle | Ideal PULSE source | Analog oscillator (e.g. comparator-based), with amplitude and frequency drift |
| Op-amps | `UniversalOpAmp2` | Real rail-to-rail op-amp: gain-bandwidth, slew rate, offset |
| M1, D1, SCR | Generic models | Real parts with their capacitances and recovery |
| Layout parasitics | None | Power-loop inductance: spikes on the switch node |

## Minimum input voltage

- The **model** works from **7 V** (discharged 2S LiPo): below that, the duty cycle saturates and the load transient is no longer handled.
- On the **board netlist**, the converter still regulates 5 A at **6 V** (duty 91 %). At 5.5 V the duty clamp holds the duty at 96 % and VOUT drops to 4.98 V ([09_board_simulation.md](09_board_simulation.md)).
- The real driver (**TPS28225**) runs from the 5 V `vcc` rail (UVLO 3.5 V typical), so it does not raise the minimum input voltage. The limit becomes the dropout of the Vin → 5 V regulator: the TPS7B6950 needs Vin ≥ 5.5 V, below the 2S minimum. An IR2104 was considered first: its 8.9 V UVLO would have raised the minimum to ≈ 10.5 V (3S at least).

## Deliberate choices

- **No UVLO**: the battery is not protected against deep discharge. This is a choice: the priority is the Pi 5, then the converter. A BMS on the battery is recommended.
- **Latched current limit** (not cycle-by-cycle): after a short, power must be removed and re-applied.
- **Destructive crowbar**: after an M1 failure, the fuse (and M1) must be replaced.

## Hardware limitations

- **USB-C**: 3 A Type-C advertisement only (no USB-PD), and VBUS stays on when no sink is attached. The Pi 5 then limits its USB ports to 600 mA unless `usb_max_current_enable=1` is set.
- **Hot loop**: the shunt sits in the loop (as in the model), so the loop is about 1.5 cm² instead of < 1 cm².
- **Thermal**: the copper areas were chosen by rule of thumb; no thermal simulation.
- **Board size**: 100 × 60 mm instead of the Pi 5's 85 × 56 mm; the holes follow the Pi 5 pattern.

## Next steps

1. ~~Open the board in KiCad 10, DRC, 3D view, regenerate the fabrication files~~ (done, [08_pcb_design.md](08_pcb_design.md)).
2. ~~Re-simulate with the hardware changes~~ (done on the board netlist, [09_board_simulation.md](09_board_simulation.md)). It changed R202, R309 and R611, and leaves two points to watch: BOOT stays only ≈ 1.5 V under its 33 V rating at 26 V input, and the crowbar dI/dt is above the SCR rating.
3. Build a prototype and measure regulation, ripple, load steps, efficiency, temperatures and each protection (with a current-limited supply first, then a battery).
