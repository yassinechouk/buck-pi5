# 1. Architecture and design choices

## Requirements

- Load: Raspberry Pi 5, which wants 5 V / 5 A over USB-C PD. On a plain 5 V port without negotiation, it limits the power available to USB peripherals.
- Source: a LiPo battery whose cell count changes with the use case (2S to 6S), i.e. 7 to 26 V.
- Main constraint: **no converter failure may destroy the Pi 5.** Protecting the battery is not a priority.
- Learning constraint: everything in **discrete analog electronics**, with no microcontroller and no controller IC.

## How the architecture evolved

| Step | Choice | Why it was dropped or kept |
|---|---|---|
| 1 | 4-switch buck-boost (5–40 V input) | Input range narrowed to 7–26 V: the input always stays above 5 V, so a buck is enough |
| 2 | Synchronous buck, 200 kHz, 2 MOSFETs, dead time | Extra control complexity (dead time, two drivers) with little learning value at this stage |
| 3 | **Asynchronous buck, 100 kHz, NMOS + Schottky** | Kept: a single controlled switch and no dead time; efficiency stays acceptable at 5 A |

## Block breakdown

The schematic `simulation/ltspice/buck_main.asc` is organized into titled blocks:

| Block | Components | Role |
|---|---|---|
| Input + reverse polarity | S1, M2, D3, R14, C2 | Fuse, blocking a reversed battery, input decoupling |
| Power stage | M1, D1, L1, C1, R7/C7 | Buck conversion |
| Regulation | U1, R2/R3, R5/C3/C6, R6/C5, R4/C4 | Type III error amplifier and soft-start |
| Sources & references | tri, vref, vref1, vcc, B1 | 1–4 V 100 kHz triangle, 2.5 V references, gate drive (ideal) |
| OVP | U2, R9/R10, C8, U3, R11/D2, U4 | 5.6 V overvoltage detection, latch, PWM shutdown |
| Crowbar | Q1/Q2, R15, R16, D6 | Shorts the output if the overvoltage persists |
| Current sensing | rs, R18/C11, U5, R19/R20 | Current image: 0.2 V/A |
| Current limit | U6, R21/R22, R17/R23/D5, U7 | 7.5 A threshold (8.0 A on the board), latch, PWM shutdown |
| Fuse | S1, B2/R13/C9, B3/C10, B4 | I²t thermal model of the fuse |

## Protection philosophy

Faults are handled in a cascade, from least to most destructive:

1. **Overcurrent** → the current limit shuts the PWM down and latches. The converter is unharmed and restarts after a power cycle.
2. **Overvoltage while regulation can still act** (drifted reference, broken loop) → the OVP shuts the PWM down and latches.
3. **Overvoltage regulation cannot stop** (MOSFET M1 shorted) → stopping the PWM no longer helps. The crowbar shorts the output, which blows the fuse and isolates the battery.

The crowbar threshold (≈ 3.4 V on `ovp`) is deliberately set above the OVP latch threshold (≈ 3.1 V). The OVP therefore always acts first, and the crowbar fires only if the output keeps rising after the PWM has stopped.
