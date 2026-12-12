# Solar cell test automation

Python tools for measuring current–voltage (IV) curves of a 6-pixel solar cell.
A Keithley SourceMeter sweeps the voltage and reads the current, and a
6-channel serial multiplexer switches between the pixels. The main GUI runs a
forward and reverse sweep on every pixel, saves one data file per pixel, and
writes a PDF report with all six IV curves.

## Hardware

| Device | Connection | Default settings |
|---|---|---|
| Keithley SourceMeter (SCPI, 2400 series command set) | RS-232 through VISA | resource `ASRL31::INSTR`, 9600 baud |
| 6-channel multiplexer | USB serial (COM port) | 115200 baud, 8N1 |

The Keithley resource name and baud rate are set at the top of `control.py`
(`DEFAULT_RESOURCE`, `DEFAULT_BAUD`). The mux COM port is picked in the GUI.

## Installation

Python 3.9 or newer on Windows (tkinter ships with the standard installer).

```bash
pip install -r requirements.txt
```

`pyvisa` needs a VISA backend. Install NI-VISA, or run `pip install pyvisa-py`
for a pure-Python backend.

## Usage

**Full IV measurement (main GUI)**

```bash
python gui.py
```

1. Enter a user name.
2. Click **CONNECT KEITHLEY**. The instrument is reset to the start-up defaults.
3. Pick the mux COM port and click **CONNECT MUX**.
4. Set start voltage, stop voltage and sweep step, then click **START SWEEP**.

When both devices are connected, the sweep button is enabled. The measurement
runs in the background, so the window stays responsive. A message box appears
when it finishes. The manual ON/OFF buttons switch the selected pixel directly.

Output files, written to the folder you run from:

| File | Content |
|---|---|
| `<user>_<pixel>_data.txt` | Voltage and current table (up sweep then down sweep), pixels numbered 0–5 |
| `plots.pdf` | IV curves of all pixels on one A4 page |
| `final_plots.pdf` | `plots.pdf` with a title page (user, date) in front |

These files are overwritten on each run, so move or rename them to keep them.

**Manual multiplexer control**

```bash
python muxgui.py
```

Open a COM port (choose *Other* to type a port that isn't listed), select a
pixel and switch it ON or OFF.

**Multiplexer self-test**

```bash
python multiplexer.py --port COM5 --cycles 1
```

Switches each pixel on for 2 s and then off, in order.

**From Python**

```python
from control import Keithley
k = Keithley.connect()
k.run_start_up_commands()
v, i, t = k.sweep(-0.2, 1.2, 0.2, direction=0)
k.constant_voltage_measure(0.5)     # current vs time at 0.5 V, plotted
k.close()
```

## File layout

| File | Purpose |
|---|---|
| `gui.py` | Main solar cell test GUI and the multi-pixel measurement routine |
| `control.py` | `Keithley` class: connection, start-up commands, voltage sweep, constant V/I measurements |
| `multiplexer_control.py` | `Multiplexer` class and the mux ON/OFF hex codes |
| `analysis.py` | Save data files, plot IV curves, build the PDF report, MPP helper |
| `muxgui.py` | Stand-alone manual multiplexer GUI |
| `multiplexer.py` | Command-line mux self-test |
| `requirements.txt` | Python dependencies |
| `CHANGES.md` | What changed in the cleanup and what still needs a hardware check |
