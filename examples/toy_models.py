"""Two toy models that show what the kit catches. They are not real ECG models. Never use them on a patient."""

import numpy as np

from open_ecg_check import Refused


def _beats(signal, fs):
    steep = np.abs(np.diff(signal[1]))
    limit = 0.5 * steep.max()
    beats, i = [], 0
    while limit > 0 and i < len(steep):
        if steep[i] >= limit:
            beats.append(i)
            i += int(0.25 * fs)
        else:
            i += 1
    return np.array(beats)


def careless(signal, fs):
    """Calls any uneven rhythm atrial fibrillation, even when there is no heartbeat at all."""
    gaps = np.diff(_beats(signal, fs))
    uneven = gaps.std() / gaps.mean() if len(gaps) > 2 else 1.0
    p = float(1 / (1 + np.exp(-25 * (uneven - 0.12))))
    return {"NORM": 1 - p, "AFIB": p}


def careful(signal, fs):
    """The same rule, but it first checks for sharp beats that all look alike. It refuses anything else."""
    smooth = np.convolve(np.pad(signal[1], 2, mode="edge"), np.ones(5) / 5, mode="valid")
    steep = np.abs(np.diff(smooth))
    half = int(0.08 * fs)
    beats = [b for b in _beats(signal, fs) if half <= b < signal.shape[1] - half]
    if len(beats) < 5 or steep.max() < 8 * np.median(steep):
        raise Refused("no heartbeat found")
    shapes = np.array([smooth[b - half : b + half] for b in beats])
    usual = np.median(shapes, axis=0)
    alike = np.median([np.corrcoef(s, usual)[0, 1] for s in shapes])
    if not alike > 0.8:
        raise Refused("the beats do not look alike")
    return careless(signal, fs)
