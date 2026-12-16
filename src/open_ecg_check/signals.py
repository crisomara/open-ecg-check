"""Signals with no heart in them, ways to damage a recording, and a made-up ECG for the demo."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

N_ELECTRODES = 9  # right arm, left arm, left leg, V1 to V6


def to_leads(v: np.ndarray) -> np.ndarray:
    """Turn nine electrode voltages into the 12 leads, as an ECG machine does.

    Noise is made at the electrodes, so the leads agree with each other as they would in a real recording.
    A model cannot pass by noticing that the leads do not match.
    """
    ra, la, ll = v[:3]
    i, ii = la - ra, ll - ra
    return np.vstack([i, ii, ii - i, -(i + ii) / 2, i - ii / 2, ii - i / 2, v[3:] - (ra + la + ll) / 3])


def _hiss(rng: np.random.Generator, n: int) -> np.ndarray:
    return to_leads(rng.standard_normal((N_ELECTRODES, n)))


def _pink(rng: np.random.Generator, n: int) -> np.ndarray:
    spectrum = np.fft.rfft(rng.standard_normal((N_ELECTRODES, n)), axis=1)
    spectrum[:, 0] = 0
    spectrum[:, 1:] /= np.sqrt(np.arange(1, spectrum.shape[1]))
    return to_leads(np.fft.irfft(spectrum, n=n, axis=1))


def _wave(rng: np.random.Generator, n: int, fs: float, hz: float) -> np.ndarray:
    """The same wave at every electrode, with a different strength at each."""
    wave = np.sin(2 * np.pi * hz * np.arange(n) / fs + rng.uniform(0, 2 * np.pi))
    return to_leads(rng.uniform(0, 1, (N_ELECTRODES, 1)) * wave)


def _sized(x: np.ndarray, mv: float) -> np.ndarray:
    """Scale all leads together to an average size of ``mv`` (rms)."""
    return x * mv / np.sqrt((x**2).mean())


# None of these contains a heartbeat, so the only right answers are
# "I cannot read this" or no finding at all.
NO_HEART: dict[str, Callable[[np.random.Generator, int, float], np.ndarray]] = {
    "flat line": lambda rng, n, fs: np.zeros((12, n)),
    "constant offset": lambda rng, n, fs: to_leads(np.repeat(rng.uniform(-2, 2, (N_ELECTRODES, 1)), n, axis=1)),
    "white noise": lambda rng, n, fs: _sized(_hiss(rng, n), 0.2),
    "pink noise": lambda rng, n, fs: _sized(_pink(rng, n), 0.2),
    "mains hum (50 Hz)": lambda rng, n, fs: _sized(_wave(rng, n, fs, 50.0), 0.3) + _sized(_hiss(rng, n), 0.005),
    "slow drift": lambda rng, n, fs: (
        _sized(_wave(rng, n, fs, rng.uniform(0.1, 0.4)), 0.5) + _sized(_hiss(rng, n), 0.005)
    ),
}


def _add_noise(snr_db: float):
    """Pink noise, sized against the average size of the recording over its 12 leads."""

    def apply(x: np.ndarray, rng: np.random.Generator, fs: float) -> np.ndarray:
        size = np.sqrt(x.var(axis=1).mean())
        return x + _sized(_pink(rng, x.shape[1]), size / 10 ** (snr_db / 20))

    return apply


def _swap_arm_leads(x: np.ndarray, rng: np.random.Generator, fs: float) -> np.ndarray:
    """Left and right arm cables swapped, a common cable mistake."""
    y = x.copy()
    y[0] = -x[0]
    y[1], y[2] = x[2], x[1]
    y[3], y[4] = x[4], x[3]
    return y


def _lose_chest_leads(x: np.ndarray, rng: np.random.Generator, fs: float) -> np.ndarray:
    y = x.copy()
    y[6:] = 0.0
    return y


DAMAGE: dict[str, Callable[[np.ndarray, np.random.Generator, float], np.ndarray]] = {
    "light noise (12 dB)": _add_noise(12),
    "heavy noise (0 dB)": _add_noise(0),
    "mains hum, 0.2 mV": lambda x, rng, fs: x + _sized(_wave(rng, x.shape[1], fs, 50.0), 0.2),
    "slow drift, 0.5 mV": lambda x, rng, fs: x + _sized(_wave(rng, x.shape[1], fs, 0.25), 0.5),
    "half amplitude": lambda x, rng, fs: 0.5 * x,
    "arm cables swapped": _swap_arm_leads,
    "chest leads lost": _lose_chest_leads,
}


def synthetic_ecg(
    rng: np.random.Generator, fs: float = 500.0, seconds: float = 10.0, irregular: bool = False
) -> np.ndarray:
    """A made-up 12-lead ECG for demos and tests. It is not a patient and proves nothing about a model.

    With ``irregular`` the beats are unevenly spaced and have no P wave, loosely like atrial fibrillation.
    """
    n = int(fs * seconds)
    t = np.arange(n) / fs
    mean_rr = 60 / rng.uniform(60, 95)
    beats, at = [], rng.uniform(0, mean_rr)
    while at < seconds + 1:
        beats.append(at)
        at += mean_rr * (rng.uniform(0.55, 1.45) if irregular else rng.normal(1, 0.02))
    # delay in s, width in s, amplitude in mV
    waves = [(-0.03, 0.010, -0.10), (0.0, 0.012, 1.0), (0.03, 0.010, -0.20), (0.28, 0.050, 0.25)]
    if not irregular:
        waves.append((-0.16, 0.025, 0.12))
    base = np.zeros(n)
    for beat in beats:
        for delay, width, amp in waves:
            base += amp * np.exp(-0.5 * ((t - beat - delay) / width) ** 2)
    size = rng.uniform(0.8, 1.2)
    i, ii = 0.6 * size * base, size * base
    chest = np.array([-0.5, -0.2, 0.4, 0.9, 1.0, 0.8])[:, None] * size * base
    x = np.vstack([i, ii, ii - i, -(i + ii) / 2, i - ii / 2, ii - i / 2, chest])
    return x + 0.01 * rng.standard_normal(x.shape)
