from pathlib import Path

import numpy as np
import pytest

import flicker
import plume
import simulate

DATA = Path(__file__).resolve().parent / "data"


def analyse(tmp_path, x, skip=0.0, segment=4096):
    simulate.write_flame(tmp_path / "run.csv", x)
    values, rate = flicker.read(tmp_path / "run.csv")
    values = values[int(skip * rate):]
    return values, rate, *flicker.spectrum(values, rate, segment)


def test_sample_rate_comes_from_the_clock_of_the_board(tmp_path):
    _, rate, _, _ = analyse(tmp_path, simulate.flame())
    assert rate == pytest.approx(1000.13, abs=0.05)


def test_flicker_of_known_frequency_is_found(tmp_path):
    _, _, f, power = analyse(tmp_path, simulate.flame(flicker=0.8, frequency=11.5))
    p = flicker.find_peak(f, power)
    assert p.verdict == "flicker"
    assert p.frequency == pytest.approx(11.5, abs=0.13)
    assert p.rms == pytest.approx(0.8, abs=0.06)


def test_interference_and_drift_are_not_called_flicker(tmp_path):
    for seed in range(5):
        _, _, f, power = analyse(tmp_path, simulate.flame(drift=2.0, comb=0.2, seed=seed))
        assert flicker.find_peak(f, power).verdict != "flicker"


def test_band_rms_of_a_sine():
    t = np.arange(20000) / 1000
    f, power = flicker.spectrum(5 * np.sin(2 * np.pi * 14 * t), 1000)
    assert flicker.band_rms(f, power, 10, 18) == pytest.approx(5 / np.sqrt(2), rel=0.01)
    assert flicker.band_rms(f, power, 20, 40) < 0.01


def test_one_burst_is_visible_second_by_second(tmp_path):
    x, rate, f, power = analyse(tmp_path, simulate.flame(seconds=10, burst=30.0), skip=1.5, segment=2048)
    seconds = flicker.rms_per_second(x, rate)
    assert flicker.band_rms(f, power, 10, 18) > 2
    assert np.median(seconds) < 0.2
    assert (seconds.max() ** 2) / (seconds ** 2).sum() > 0.9


def test_room_temperature_from_a_short_cooling_record(tmp_path):
    simulate.write_board(tmp_path / "cooling.csv", *simulate.board(30, room=31.7, start=38.24, time_constant=98))
    t, _, T = plume.read(tmp_path / "cooling.csv")
    c = plume.fit_cooling(t, T)
    assert c.room == pytest.approx(31.7, abs=0.3)
    assert c.time_constant == pytest.approx(98, abs=6)


def recorded(name, skip=0.0, segment=4096):
    x, rate = flicker.read(next((DATA / "flicker").glob(f"flicker_*_{name}.csv")))
    x = x[int(skip * rate):]
    return x, *flicker.spectrum(x, rate, segment)


def test_no_flicker_in_the_three_recordings_in_still_air():
    for name, mean, rms in (("two_candles_A0", 27, 0.90), ("two_candles_far", 43, 0.99), ("two_candles_pinhole", 67, 0.66)):
        x, f, power = recorded(name)
        assert x.mean() == pytest.approx(mean, abs=0.5)
        assert flicker.band_rms(f, power, 1, 40) == pytest.approx(rms, abs=0.005)
        assert flicker.find_peak(f, power).verdict != "flicker"


def test_recordings_with_and_without_blowing_give_the_values_of_the_report():
    for name, expected in (("noblow_side_1candle", (0.59, 0.33, 0.29)), ("blow_side_1candle", (3.23, 4.14, 2.15))):
        _, f, power = recorded(name, 1.5, 2048)
        assert [flicker.band_rms(f, power, *band) for band in flicker.BANDS.values()] == pytest.approx(expected, abs=0.005)


def test_one_second_holds_almost_all_of_the_blowing_signal():
    x, rate = flicker.read(next((DATA / "flicker").glob("flicker_*_blow_side_1candle.csv")))
    assert flicker.rms_per_second(x, rate) == pytest.approx([4.22, 0.25, 0.14, 0.99, 9.06, 0.45, 0.83, 0.88, 1.03], abs=0.006)


def test_the_four_recordings_with_an_open_wire_show_the_same_level():
    for name in ("one_candle", "two_touching", "two_candles", "two_candles_nohand"):
        assert 380 < recorded(name)[0].mean() < 410


def test_temperatures_above_the_candle():
    t, _, T = plume.read(DATA / "plume" / "plume_20261221_182248_ambient.csv")
    room = plume.fit_cooling(t, T)
    assert (room.room, room.time_constant) == pytest.approx((31.7, 98), abs=0.5)
    rise = {}
    for z in (12, 20, 30):
        t, _, T = plume.read(next((DATA / "plume").glob(f"plume_*_h{z}cm.csv")))
        rise[z] = plume.second_half(t, T)[0] - room.room
    assert list(rise.values()) == pytest.approx([23.8, 24.5, 13.5], abs=0.06)
    assert rise[20] / rise[30] == pytest.approx(1.81, abs=0.01)
    assert plume.expected_ratio(20, 30) == pytest.approx(1.97, abs=0.01)


def test_diameter_from_the_literature_formula():
    assert 1000 * flicker.implied_diameter(12.2) == pytest.approx(15.1, abs=0.1)
