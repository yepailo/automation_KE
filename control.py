"""Keithley SourceMeter control over VISA (serial).

All SCPI strings are unchanged from the original control.py.
"""
import logging
import time

import pyvisa

log = logging.getLogger(__name__)

DEFAULT_RESOURCE = "ASRL31::INSTR"
DEFAULT_BAUD = 9600

# Pause after each configuration command. The instrument talks at 9600 baud,
# so these delays are kept at the values the original code used.
COMMAND_DELAY = 0.1      # between sweep / measurement setup commands
STARTUP_DELAY = 0.01     # between start-up commands
SWEEP_SETTLE = 1.0       # after :INIT before :READ?

START_UP_COMMANDS = [
    "*RST",
    ":SYST:TIME:RES:AUTO 1",
    ":SYST:BEEP:STAT 1",
    ":SOUR:FUNC CURR",
    ":SENS:FUNC:CONC OFF",
    ":SENS:AVER:STAT OFF",
    ":SENS:CURR:NPLC 0.01",
    ":SENS:VOLT:NPLC 0.01",
    ":SENS:RES:NPLC 0.01",
    ":SENS:FUNC 'VOLT'",
    ":SENS:VOLT:RANG 1e1",
    ":TRIG:DEL 0.0",
    ":SYST:AZER:STAT OFF",
    ":SOUR:DELAY 0.0",
    ":DISP:ENAB ON",
]

_CURRENT_ALIASES = {"current", "curr", "c"}
_VOLTAGE_ALIASES = {"voltage", "volt", "v"}


def _parse(response, n_fields):
    """Split a comma separated :READ? response into n_fields interleaved lists."""
    data = [float(val) for val in response.split(",")]
    return tuple(data[i::n_fields] for i in range(n_fields))


class Keithley:
    """Thin wrapper around the pyvisa resource for the SourceMeter."""

    def __init__(self, resource):
        self.resource = resource

    @classmethod
    def connect(cls, resource_name=DEFAULT_RESOURCE, baud=DEFAULT_BAUD):
        """Open the instrument and print its *IDN?. Raises on failure."""
        rm = pyvisa.ResourceManager()
        log.info("VISA resources: %s", rm.list_resources())
        resource = rm.open_resource(resource_name)
        try:
            resource.set_visa_attribute(pyvisa.constants.VI_ATTR_ASRL_BAUD, baud)
            resource.timeout = None
            log.info("Connected: %s", resource.query("*IDN?").strip())
        except Exception:
            resource.close()
            raise
        return cls(resource)

    # -- low level -------------------------------------------------------
    def write(self, command, delay=0.0):
        self.resource.write(command)
        if delay:
            time.sleep(delay)

    def write_all(self, commands, delay=0.0):
        for command in commands:
            self.write(command, delay)

    def query(self, command):
        return self.resource.query(command)

    def close(self):
        self.resource.close()

    # -- configuration ---------------------------------------------------
    def run_start_up_commands(self):
        """Reset the instrument and set all parameters to their defaults."""
        self.write_all(START_UP_COMMANDS, STARTUP_DELAY)

    def set_sensor_type(self, sensor_type):
        """Set sensing to current ('curr') or voltage ('volt')."""
        sensor_type = sensor_type.lower()
        if sensor_type in _CURRENT_ALIASES:
            self.write(':SENS:FUNC "CURR"')
        elif sensor_type in _VOLTAGE_ALIASES:
            self.write(':SENS:FUNC "VOLT"')
        else:
            raise ValueError(f"Unknown sensor setting: {sensor_type!r}")

    def set_source_type(self, source_type):
        """Set the source to current ('curr') or voltage ('volt')."""
        source_type = source_type.lower()
        if source_type in _CURRENT_ALIASES:
            self.write(":SOUR:FUNC CURRENT")
        elif source_type in _VOLTAGE_ALIASES:
            self.write(":SOUR:FUNC VOLT")
        else:
            raise ValueError(f"Unknown source setting: {source_type!r}")

    # -- measurements ----------------------------------------------------
    def sweep(self, start, stop, step, direction=0):
        """Linear voltage sweep. direction 0 = up, anything else = down.

        Returns (voltages, currents, times) as lists.
        """
        if step <= 0:
            raise ValueError("step must be positive")
        # round() instead of int(): (1.2 - -0.2) / 0.2 is 6.999..., which
        # int() would truncate and drop a point for some ranges.
        sweep_points = round((stop - start) / step) + 1

        setup = [
            ":FORM:ELEM VOLT,CURR,TIME",
            ":SOUR:FUNC VOLT",
            ':SENS:FUNC "CURR"',
            ":SENSE:CURR:PROT 0.3",
            ":SOUR:VOLT:MODE SWE",
            ":SOUR:SWE:RANG FIX",
            ":SOUR:SWE:SPAC LIN",
            ":SOUR:SWE:DIR UP" if direction == 0 else ":SOUR:SWE:DIR DOWN",
            f":SOUR:VOLT:START {start}",
            f":SOUR:VOLT:STEP {step}",
            f":SOUR:VOLT:STOP {stop}",
            f":SOUR:SWE:POIN {sweep_points}",
            f":TRIG:COUN {sweep_points}",
            ":SOUR:DEL 0.5",
        ]
        self.write_all(setup, COMMAND_DELAY)
        try:
            self.write(":OUTP ON")
            self.write(":INIT", SWEEP_SETTLE)
            response = self.query(":READ?")
        finally:
            # Always switch the output off, even if the read fails.
            self.write(":OUTP OFF")

        vvalues, cvalues, tvalues = _parse(response, 3)
        log.info("Sweep %s done: %d points", "up" if direction == 0 else "down", len(vvalues))
        log.debug("V=%s\nI=%s\nt=%s", vvalues, cvalues, tvalues)
        return vvalues, cvalues, tvalues

    def constant_voltage_measure(self, level, plot=True):
        """Measure current over time at a fixed voltage. Returns (currents, times)."""
        self.write_all([
            ":SOUR:FUNC VOLT",
            ':SENS:FUNC "CURR"',
            ":SENSE:CURR:PROT 0.2",
            ":SOUR:VOLT:MODE FIX",
            ":SOUR:VOLT:LEV %f" % level,
            ":FORM:ELEM CURR,TIME",
        ])
        try:
            self.write_all([":OUTP ON", ":INIT", ":TRIG:COUN 5", ":SOUR:DEL 0.1"])
            response = self.query(":READ?")
            time.sleep(1)
        finally:
            self.write(":OUTP OFF")
        cvalues, tvalues = _parse(response, 2)
        if plot:
            _plot_vs_time(tvalues, cvalues, "CURRENT(A)")
        return cvalues, tvalues

    def constant_current_measure(self, level, plot=True):
        """Measure voltage over time at a fixed current. Returns (voltages, times)."""
        self.write_all([
            ":SOUR:FUNC CURR",
            ':SENS:FUNC "VOLT"',
            ":SENSE:VOLT:PROT 10",
            ":SOUR:CURR:MODE FIX",
            ":SOUR:CURR:%f" % level,  # unchanged from original, see CHANGES.md
            ":FORM:ELEM VOLT,TIME",
            ":SYST:RSEN ON",
        ])
        try:
            self.write_all([":OUTP ON", ":INIT", ":TRIG:COUN 10", ":SOUR:DEL 1"])
            response = self.query(":READ?")
            time.sleep(1)
        finally:
            self.write_all([":SYST:RSEN OFF", ":OUTP OFF"])
        vvalues, tvalues = _parse(response, 2)
        if plot:
            _plot_vs_time(tvalues, vvalues, "VOLT(v)")
        return vvalues, tvalues


def _plot_vs_time(tvalues, values, ylabel):
    import matplotlib.pyplot as plt

    plt.plot(tvalues, values)
    plt.xlabel("TIME(s)")
    plt.ylabel(ylabel)
    plt.show()
