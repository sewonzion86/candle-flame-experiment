import sys
from pathlib import Path

import numpy as np


def flame(seconds=20, rate=1000.13, mean=47.0, flicker=0.0, frequency=11.5, drift=1.0, comb=0.15, noise=0.3, burst=0.0, seed=1):
    rng = np.random.default_rng(seed)
    n = int(seconds * rate)
    t = np.arange(n) / rate
    slow = np.cumsum(rng.normal(size=n))
    slow -= np.linspace(slow[0], slow[-1], n)
    x = mean + drift * slow / slow.std() + rng.normal(scale=noise, size=n)
    for k in range(2, 8):
        x += np.sqrt(2) * comb * np.sin(2 * np.pi * 12.95 * k * t + k)
    x += np.sqrt(2) * flicker * np.sin(2 * np.pi * frequency * t)
    x += burst * np.exp(-((t - 4.7) / 0.18) ** 2) * np.sin(2 * np.pi * 13.5 * t)
    return np.clip(np.round(x), 0, 1023).astype(int)


def board(seconds, room=31.7, start=38.24, gas=None, time_constant=98.0, pressure=96700.0, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(0, seconds + 0.01, 0.02)
    end = room if gas is None else gas
    T = end + (start - end) * np.exp(-t / time_constant) + rng.normal(scale=0.011, size=len(t))
    p = pressure - 2.5 * (T - start) + rng.normal(scale=2.5, size=len(t))
    return t, p, np.round(T, 2)


def write_flame(path, x, rate=1000.13):
    with open(path, "w") as f:
        f.write("# simulated\n")
        for i, v in enumerate(x, 1):
            f.write(f"{v}\n")
            if i % 1000 == 0:
                f.write(f"T{round(1000 * i / rate)}\n")


def write_board(path, t, p, T):
    with open(path, "w") as f:
        f.write("t_ms,P_Pa,T_C\n")
        f.writelines(f"{1000 * a:.0f},{b:.1f},{c:.2f}\n" for a, b, c in zip(t, p, T))


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "simulated")
    out.mkdir(exist_ok=True)
    write_flame(out / "still.csv", flame())
    write_flame(out / "flicker.csv", flame(flicker=0.8))
    write_flame(out / "blow.csv", flame(seconds=10, burst=30.0))
    write_board(out / "cooling.csv", *board(30))
    write_board(out / "plume_20cm.csv", *board(60, start=42.3, gas=56.2, time_constant=6.0))
    write_board(out / "plume_30cm.csv", *board(60, start=41.9, gas=45.2, time_constant=6.0))
