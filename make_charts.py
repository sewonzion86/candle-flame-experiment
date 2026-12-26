from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import flicker
import plume

ROOT = Path(__file__).resolve().parent
INK, BLUE, COPPER, GREY, SOFT, GRID = "#1B2530", "#1B5E9B", "#C4561B", "#8A949D", "#5B6670", "#E3E7EA"
plt.rcParams.update({"font.family": ["Fira Sans", "DejaVu Sans"], "font.size": 11, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": GREY,
                     "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8})


def flame(name, skip=0.0):
    x, rate = flicker.read(next((ROOT / "data" / "flicker").glob(f"flicker_*_{name}.csv")))
    return x[int(skip * rate):], rate


def board(name):
    return plume.read(next((ROOT / "data" / "plume").glob(f"plume_*_{name}.csv")))


def plain(ax):
    ax.set_yticks([0.01, 0.1, 1], ["0.01", "0.1", "1"])


def save(fig, name):
    fig.savefig(ROOT / "images" / name, dpi=170, facecolor="white")
    plt.close(fig)


def raw_signals():
    fig, axes = plt.subplots(2, 1, figsize=(9, 4.8), sharex=True, sharey=True, layout="constrained")
    for ax, name, color, title in zip(axes, ("noblow_side_1candle", "blow_side_1candle"), (BLUE, COPPER), ("Still air", "Gentle blowing from the side")):
        x, rate = flame(name)
        ax.plot(np.arange(len(x)) / rate, x, color=color, lw=0.7)
        ax.axvspan(0, 1.5, color=GREY, alpha=0.18, lw=0)
        ax.set_title(title, loc="left", fontsize=12)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.set_ylabel("Counts")
    axes[0].text(0.1, 140, "left out", color=SOFT)
    axes[1].annotate("one burst holds 94%\nof the energy", (4.75, 145), (5.7, 105), color=INK, arrowprops={"arrowstyle": "-", "color": SOFT, "lw": 0.8})
    axes[1].set_xlabel("Time (s)")
    axes[1].set_xlim(0, 10)
    save(fig, "raw_signals.png")


def spectra():
    fig, ax = plt.subplots(figsize=(6, 4.2), layout="constrained")
    ax.axvspan(10, 18, color=GREY, alpha=0.18, lw=0)
    for name, color, label, y in (("noblow_side_1candle", BLUE, "still air", 0.075), ("blow_side_1candle", COPPER, "blowing", 1.25)):
        x, rate = flame(name, 1.5)
        f, power = flicker.spectrum(x, rate, 2048)
        ax.semilogy(f, np.sqrt(power), color=color, lw=1.8)
        ax.text(33.3, y, label, ha="center", color=INK)
    ax.text(14, 3.3, "10 to 18 Hz", ha="center", color=SOFT)
    ax.set_xlim(1, 60)
    ax.set_ylim(0.008, 5)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Fluctuation (counts/√Hz)")
    ax.grid(axis="y", color=GRID, lw=0.8)
    plain(ax)
    save(fig, "spectra.png")


def interference():
    fig, axes = plt.subplots(3, 1, figsize=(9, 5.4), sharex=True, sharey=True, layout="constrained")
    for ax, name, title in zip(axes, ("two_candles_A0", "two_candles_far", "two_candles_pinhole"), ("Sensor at 10 cm", "Sensor at 25 to 30 cm", "Sensor at 20 cm behind a pinhole")):
        x, rate = flame(name)
        f, power = flicker.spectrum(x, rate, 8192)
        ax.semilogy(f, np.sqrt(power), color=BLUE, lw=1.2)
        for k in range(2, 8):
            ax.axvline(12.95 * k, color=COPPER, lw=0.8, ls=(0, (4, 3)), zorder=0)
        ax.set_title(title, loc="left", fontsize=12)
        ax.grid(axis="y", color=GRID, lw=0.8)
        plain(ax)
    axes[1].set_ylabel("Fluctuation (counts/√Hz)")
    axes[0].set_title("narrow lines every 13 Hz: electronics, not flame", loc="right", fontsize=11, color=COPPER)
    axes[2].set_xlabel("Frequency (Hz)")
    axes[2].set_xlim(1, 100)
    axes[2].set_ylim(0.006, 1.5)
    save(fig, "interference.png")


def levels():
    runs = (("one_candle", "one candle"), ("two_touching", "two touching"), ("two_candles", "two candles"), ("two_candles_nohand", "no hand near"),
            ("two_candles_A0", "10 cm"), ("two_candles_far", "25 to 30 cm"), ("two_candles_pinhole", "20 cm, pinhole"))
    fig, ax = plt.subplots(figsize=(6, 4.2), layout="constrained")
    v = [flame(name)[0].mean() for name, _ in runs]
    ax.barh(range(7), v, height=0.62, color=[GREY] * 4 + [BLUE] * 3)
    for i, a in enumerate(v):
        ax.text(a + 10, i, f"{a:.0f}", va="center")
    ax.axvline(770, color=INK, lw=1, ls=(0, (4, 3)))
    ax.text(758, 5.6, "without a flame:\nabout 770", ha="right", va="center", color=SOFT)
    ax.text(758, 1.5, "wire open:\nthe same number\nwhatever burns", ha="right", va="center", color=SOFT)
    ax.set_yticks(range(7), [label for _, label in runs])
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 800)
    ax.set_xlabel("Mean reading (counts of 1023)")
    save(fig, "open_wire.png")


def airflow():
    fig, ax = plt.subplots(figsize=(6, 4.2), layout="constrained")
    x = np.arange(3)
    for shift, name, color, label in ((-0.2, "noblow_side_1candle", BLUE, "still air"), (0.2, "blow_side_1candle", COPPER, "gentle blowing")):
        signal, rate = flame(name, 1.5)
        f, power = flicker.spectrum(signal, rate, 2048)
        v = [flicker.band_rms(f, power, *band) for band in flicker.BANDS.values()]
        ax.bar(x + shift, v, width=0.36, color=color, label=label)
        for a, b in zip(x + shift, v):
            ax.text(a, b + 0.07, f"{b:.2f}", ha="center", fontsize=10)
    ax.set_xticks(x, [f"{low} to {high} Hz" for low, high in flicker.BANDS.values()])
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel("Fluctuation (counts, RMS)")
    ax.legend(frameon=False, loc="upper right")
    save(fig, "airflow.png")


def plume_chart():
    t, _, T = plume.read(ROOT / "data" / "plume" / "plume_20261221_182248_ambient.csv")
    room = plume.fit_cooling(t, T).room
    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained")
    heights = np.array([12, 20, 30])
    rise = []
    for z, color in zip(heights, (COPPER, BLUE, GREY)):
        t, _, T = board(f"h{z}cm")
        left.plot(t, T, color=color, lw=1.8)
        left.text(t[-1] + 1, T[-1], f"{z} cm", va="center")
        rise.append(plume.second_half(t, T)[0] - room)
    left.set_xlim(0, 68)
    left.set_ylim(35, 61)
    left.set_xlabel("Time above the flame (s)")
    left.set_ylabel("Temperature of the board (°C)")
    left.grid(axis="y", color=GRID, lw=0.8)
    s = np.linspace(15, 34, 100)
    right.plot(s, rise[-1] * (30 / s) ** (5 / 3), color=GREY, lw=2, ls=(0, (5, 3)))
    right.plot(heights, rise, "o", color=BLUE, ms=10)
    right.text(18.0, 34.5, "plume theory through\nthe point at 30 cm", color=SOFT)
    right.text(12.0, rise[0] - 6.2, "inside or next to\nthe flame?", ha="center", ma="center", color=SOFT)
    right.set_xlim(8, 34)
    right.set_ylim(0, 45)
    right.set_xlabel("Height above the candle (cm)")
    right.set_ylabel("Warmer than the room by (°C)")
    right.grid(axis="y", color=GRID, lw=0.8)
    save(fig, "plume.png")


if __name__ == "__main__":
    raw_signals()
    spectra()
    interference()
    levels()
    airflow()
    plume_chart()
