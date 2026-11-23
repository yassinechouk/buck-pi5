# Hardware (KiCad)

Coming next: schematic and PCB, based on the circuit validated in `simulation/ltspice/buck_main.asc`.

Planned (see [docs/06_limitations.md](../../docs/06_limitations.md)):
- IR2104 bootstrap driver (HO output, SD tied to the protections);
- real parts: 40–60 V NMOS, 45 V Schottky, SCR (I_TSM > 300 A), TL431, `vcc` regulator;
- layout: minimal power loop, Kelvin-connected shunt, analog section kept away from the switch node.
