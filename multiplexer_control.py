"""6-channel serial multiplexer control.

Single source of truth for the mux hex codes (unchanged from the original).
Pixels are numbered 0-5 in code and shown as 1-6 in the GUIs.
"""
import logging
import time

import serial

log = logging.getLogger(__name__)

PIXEL_COUNT = 6
BAUD = 115200
DEFAULT_SETTLE = 2.0  # seconds to wait after each switch during measurements

MUX_ON = [
    "AA0100000000BB",  # Pixel 1
    "AA0101000000BB",  # Pixel 2
    "AA0102000000BB",  # Pixel 3
    "AA0103000000BB",  # Pixel 4
    "AA0104000000BB",  # Pixel 5
    "AA0105000000BB",  # Pixel 6
]
MUX_OFF = [
    "AA0100000100BB",  # Pixel 1
    "AA0101000100BB",  # Pixel 2
    "AA0102000100BB",  # Pixel 3
    "AA0103000100BB",  # Pixel 4
    "AA0104000100BB",  # Pixel 5
    "AA0105000100BB",  # Pixel 6
]


class Multiplexer:
    def __init__(self, port):
        """Open the mux serial port. Raises serial.SerialException on failure."""
        self.port = port
        self.ser = serial.Serial(
            port=port, baudrate=BAUD,
            bytesize=serial.EIGHTBITS, parity=serial.PARITY_NONE,
        )

    @property
    def is_open(self):
        return self.ser.is_open

    def close(self):
        self.ser.close()

    def send(self, hex_command, settle=0.0):
        self.ser.write(bytes.fromhex(hex_command))
        if settle:
            time.sleep(settle)

    def pixel_on(self, pixel, settle=0.0):
        _check(pixel)
        log.info("Selecting pixel %d", pixel + 1)
        self.send(MUX_ON[pixel], settle)

    def pixel_off(self, pixel, settle=0.0):
        _check(pixel)
        log.info("Turning off pixel %d", pixel + 1)
        self.send(MUX_OFF[pixel], settle)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _check(pixel):
    if not 0 <= pixel < PIXEL_COUNT:
        raise ValueError(f"pixel must be 0-{PIXEL_COUNT - 1}, got {pixel}")
