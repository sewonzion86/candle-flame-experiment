import argparse
import csv
import math
from collections import namedtuple

import numpy as np
from scipy.optimize import curve_fit

Cooling = namedtuple("Cooling", "room start time_constant spread")


def read(path):
    rows = [[float(v) for v in r] for r in csv.reader(open(path)) if len(r) == 3 and r[0].strip().isdigit()]
    t, p, T = np.array(rows).T
    return (t - t[0]) / 1000, p, T


def cooling_curve(t, room, start, time_constant):
    return room + (start - room) * np.exp(-t / time_constant)


def fit_cooling(t, T):
    best, _ = curve_fit(cooling_curve, t, T, p0=(T[-1] - 3, T[0], 60.0))
    return Cooling(*best, float(np.std(T - cooling_curve(t, *best))))


def second_half(t, T):
    late = t >= t[-1] / 2
    return T[late].mean(), T[late].std()


def expected_ratio(low, high):
    return (high / low) ** (5 / 3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cooling")
    parser.add_argument("runs", nargs="*", metavar="HEIGHT_CM=FILE")
    args = parser.parse_args()
    t, _, T = read(args.cooling)
    c = fit_cooling(t, T)
    print(f"room {c.room:.1f} C, time constant {c.time_constant:.0f} s, spread of the fit {c.spread:.3f} C")
    for item in args.runs:
        height, name = item.split("=", 1)
        t, _, T = read(name)
        mean, spread = second_half(t, T)
        print(f"{float(height):5.0f} cm   {mean:.1f} C   {mean - c.room:+.1f} C above the room, spread {spread:.2f} C")
