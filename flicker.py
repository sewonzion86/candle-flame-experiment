import argparse
import math
from collections import namedtuple

import numpy as np
from scipy.signal import butter, sosfiltfilt, welch

Peak = namedtuple("Peak", "frequency rms verdict")
BANDS = {"slow wobble": (1, 8), "flutter": (10, 18), "fast": (20, 40)}


def read(path):
    values, clock, rate = [], [], None
    for line in open(path):
        line = line.strip()
        if line.isdigit():
            values.append(int(line))
        elif line.startswith("#") and "fs=" in line:
            rate = float(line.split("fs=")[1].split()[0])
        elif line[:1] == "T" and line[1:].isdigit():
            clock.append((len(values), int(line[1:])))
    if rate is None and len(clock) > 1:
        rate = 1000 * (clock[-1][0] - clock[0][0]) / (clock[-1][1] - clock[0][1])
    return np.array(values, float), rate or 1000.0


def spectrum(x, rate, segment=4096):
    return welch(x, rate, window="hann", nperseg=min(segment, len(x)), detrend="constant")


def band_rms(f, power, low, high):
    df = f[1] - f[0]
    return math.sqrt(power[round(low / df):round(high / df) + 1].sum() * df)


def find_peak(f, power, low=2.0, high=40.0, times=3.0, counts=0.5):
    step = max(1, int(round(1 / (f[1] - f[0]))))
    best = Peak(None, 0.0, "no peak")
    for i in np.flatnonzero((f >= low) & (f <= high)):
        if power[i] != power[max(i - step, 0):i + step + 1].max():
            continue
        if power[i] < times * max(power[i - step], power[min(i + step, len(f) - 1)]):
            continue
        rms = band_rms(f, power, f[i] - 1, f[i] + 1)
        if rms > best.rms:
            best = Peak(f[i], rms, "flicker" if rms >= counts else "too weak")
    return best


def rms_per_second(x, rate, low=10.0, high=18.0):
    y = sosfiltfilt(butter(4, (low, high), "bandpass", fs=rate, output="sos"), x - x.mean())
    n = int(round(rate))
    return np.array([y[i:i + n].std() for i in range(0, len(y) - n + 1, n)])


def implied_diameter(frequency):
    return (1.5 / frequency) ** 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--skip", type=float, default=0.0)
    args = parser.parse_args()
    x, rate = read(args.file)
    x = x[int(args.skip * rate):]
    f, power = spectrum(x, rate, 4096 if len(x) > 15000 else 2048)
    print(f"{len(x) / rate:.1f} s at {rate:.2f} Hz, mean {x.mean():.0f} counts, spread {x.std():.2f} counts")
    for name, (low, high) in BANDS.items():
        print(f"  {name:12s} {low:3d} to {high:2d} Hz   {band_rms(f, power, low, high):6.2f} counts")
    p = find_peak(f, power)
    print("  strongest peak: " + (f"{p.frequency:.2f} Hz with {p.rms:.2f} counts, {p.verdict}" if p.frequency else p.verdict))
    print("  10 to 18 Hz, second by second: " + " ".join(f"{v:.2f}" for v in rms_per_second(x, rate)))
