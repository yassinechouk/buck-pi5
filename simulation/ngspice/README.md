# Board-level simulation (ngspice)

The LTspice files in `../ltspice/` simulate the *design model* (ideal driver, ideal
triangle, ideal references). This folder simulates the *board*: the netlist is generated
from the KiCad schematic (`design.json`: every part and every net of the eight sheets), so every part and every wire of
the eight sheets is in the circuit, with a model for each real part.

```
pip install numpy matplotlib          # ngspice 42+ must be on the PATH
python simulation/ngspice/run.py      # all testbenches (~15 min on 2 cores), raw data in out/
python simulation/ngspice/analyze.py  # measurements -> results.json
python simulation/ngspice/plots.py    # figures -> images/hw_*.png
```

| File | Role |
|---|---|
| `design.json` | parts (value, footprint, MPN) and nets of the KiCad schematic |
| `build_netlist.py` | design.json → `board.cir` (one SPICE element per schematic part, KiCad net names) |
| `models/parts.lib` | part models, each fitted to the datasheet values written next to it |
| `run.py` | testbenches: battery, I²t fuse, load, injected faults |
| `analyze.py` | measurements |
| `plots.py` | figures |
| `results.json` | last measured values |

Results and discussion: [`docs/09_board_simulation.md`](../../docs/09_board_simulation.md).
