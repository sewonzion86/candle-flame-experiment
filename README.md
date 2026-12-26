# Does a candle flicker at a fixed rate?

[![tests](https://github.com/sewonzion86/candle-flame-experiment/actions/workflows/tests.yml/badge.svg)](https://github.com/sewonzion86/candle-flame-experiment/actions/workflows/tests.yml)

Flames above a small burner pulse at a steady rate, about 10 to 20 times per second. I wanted to see this on a candle with parts from a hobby kit: an Arduino Nano, an infrared flame sensor and a pressure and temperature board. The flame did not show it. What I found on the way was worth more than the answer.

| Still flame | Flame in a gentle side wind |
|---|---|
| ![Still flame with the sensor in front](images/still_flame.jpg) | ![Flame bent by the airflow](images/flame_in_the_airflow.jpg) |

## What came out

| Question | Answer |
|---|---|
| Does the flame pulse in still air? | No clear sign of it in three runs of 20 s. The sensor saw changes below one count |
| Does a side wind change the light? | Yes, about twelve times stronger between 10 and 18 Hz, but almost all of it in one burst |
| Does the air above the flame cool as theory says? | From 20 to 30 cm yes, within 8%. At 12 cm no |
| Can the board measure the pressure in the plume? | No. It measured its own temperature |

![Sensor signal in still air and with gentle blowing](images/raw_signals.png)

| Strength in three frequency bands | Spectrum |
|---|---|
| ![Fluctuation in three frequency bands](images/airflow.png) | ![Spectrum with and without blowing](images/spectra.png) |

![Temperature above the candle against time and height](images/plume.png)

## Four traps I fell into

**1. An open wire looks like data.** In the first four runs the sensor was not connected to the input. The readings were steady at about 400 counts and looked fine. They did not change between one candle and two, and that gave it away. A small test sketch, `analog_pin_probe`, then found the open pin.

<img src="images/open_wire.png" alt="Mean reading of each run" width="60%">

**2. The largest peak is not always the flame.** A comb of narrow lines, 13 Hz apart, showed up in every run whatever the flame did. It comes from the electronics. Now a peak only counts as flicker if it stands three times above its neighbours and carries at least half a count.

![Spectra of the three runs in still air](images/interference.png)

**3. An average can hide one event.** The factor of twelve is correct, but 94% of it comes from 0.9 s of a 10 s run. Without that burst, the factor is 2 to 3. I only saw this when I looked at the signal second by second.

**4. A sensor in hot air reports on itself.** The pressure fell by up to 62 Pa above the flame. A plume this small can change the pressure by about 0.1 Pa. The rest was the board warming up.

## Try it

All recordings are in `data/`, also the four with the open wire.

```bash
pip install -r requirements.txt
python flicker.py data/flicker/flicker_20261221_180358_blow_side_1candle.csv --skip 1.5
python plume.py data/plume/plume_20261221_182248_ambient.csv 20=data/plume/plume_20261221_182058_h20cm.csv
python make_charts.py
python -m pytest -q
```

To record your own you need an Arduino Nano, a flame sensor module with an analog output, and a BMP280 board. Wiring: sensor `AO` to `A0`; BMP280 `SDA` to `A4`, `SCL` to `A5`, `CSB` to 3.3 V, `SDO` to ground.

```bash
python record.py COM5 still.csv --seconds 20
```

No hardware? `python simulate.py` writes signals with a known flicker, interference, a burst and a cooling board, in the same format.

| Path | Content |
|---|---|
| `data/` | The recordings of 21 December 2026: ten of the flame, five of the plume |
| `arduino/flicker_logger/` | Reads the flame sensor 1000 times per second |
| `arduino/plume_logger/` | Reads the BMP280 50 times per second, without a library |
| `arduino/analog_pin_probe/`, `i2c_pin_diag/`, `bmp280_test/` | Small sketches that check the wiring |
| `record.py` | Saves the serial data and stops if the board gets hotter than 60 °C |
| `windows/flicker.ps1`, `plume.ps1` | The PowerShell scripts that made these recordings, with a first evaluation on the screen |
| `flicker.py` | Spectrum, strength in each band, peak rule, second-by-second check |
| `plume.py` | Room temperature from a cooling curve, temperature rise at each height |
| `simulate.py`, `test_candle.py` | Signals with a known answer, and tests that also repeat the numbers of the report from the recordings |
| `reports/candle-flame-report.pdf` | The full report |

## Limits

- One run for each condition, a sensor held by hand and close to its limit, and candles of unknown diameter.
- The result does not contradict the known flicker rate. My sensor could not have seen a weak one.
- Next time: a sensor on a stand behind a filter, a wider candle, and a camera at 240 frames per second to check.

---

Sewon Zion S, B.E. Aeronautical Engineering. More projects: [github.com/sewonzion86](https://github.com/sewonzion86)
