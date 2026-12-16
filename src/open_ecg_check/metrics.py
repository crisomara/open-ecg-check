"""The few statistics the report needs, with nothing but NumPy."""

from __future__ import annotations

import math

import numpy as np


def wilson(hits: int, total: int, z: float = 1.959964) -> tuple[float, float]:
    """95 % Wilson interval for a proportion."""
    if total == 0:
        return (math.nan, math.nan)
    p = hits / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def auc(y: np.ndarray, score: np.ndarray) -> float:
    """Area under the ROC curve, ties counted as half."""
    y = np.asarray(y, dtype=bool)
    n_pos, n_neg = int(y.sum()), int((~y).sum())
    if n_pos == 0 or n_neg == 0:
        return math.nan
    _, inverse, counts = np.unique(score, return_inverse=True, return_counts=True)
    ranks = (np.cumsum(counts) - (counts - 1) / 2)[inverse]
    return float((ranks[y].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def auc_interval(y, score, rng: np.random.Generator, draws: int = 1000) -> tuple[float, float]:
    """95 % bootstrap interval, resampling people with and without the finding separately."""
    y, score = np.asarray(y, dtype=bool), np.asarray(score, dtype=float)
    pos, neg = np.flatnonzero(y), np.flatnonzero(~y)
    if len(pos) == 0 or len(neg) == 0:
        return (math.nan, math.nan)
    values = []
    for _ in range(draws):
        idx = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        values.append(auc(y[idx], score[idx]))
    lo, hi = np.percentile(values, [2.5, 97.5])
    return (float(lo), float(hi))


def cutoff_for_sensitivity(y, score, target: float) -> float:
    """Highest cut-off that still finds at least ``target`` of the cases given."""
    cases = np.sort(np.asarray(score, dtype=float)[np.asarray(y, dtype=bool)])[::-1]
    need = max(1, math.ceil(target * len(cases) - 1e-9))
    return float(cases[need - 1])
