"""Stand-alone mux test: switches each pixel on for 2 s, then off.

Usage:  python multiplexer.py [--port COM5] [--cycles 1]
Nothing runs on import any more.
"""
import argparse
import logging

from multiplexer_control import PIXEL_COUNT, Multiplexer


def cycle_pixels(mux, cycles=1, on_time=2.0):
    for _ in range(cycles):
        for pixel in range(PIXEL_COUNT):
            mux.pixel_on(pixel, settle=on_time)
            mux.pixel_off(pixel)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM5")
    parser.add_argument("--cycles", type=int, default=1)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    with Multiplexer(args.port) as mux:
        cycle_pixels(mux, args.cycles)


if __name__ == "__main__":
    main()
