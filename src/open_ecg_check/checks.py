"""The three checks: signals with no heart, damaged recordings, and local accuracy."""

from __future__ import annotations

import numpy as np

from . import metrics
from .data import Dataset, read_signal
from .model import Predict, ask
from .signals import DAMAGE, NO_HEART, synthetic_ecg

MIN_CASES = 20  # with fewer people with or without a finding, no accuracy figure is given


def _findings(answer: dict[str, float], cutoff: float, normal: str) -> set[str]:
    return {k for k, p in answer.items() if p >= cutoff and k != normal}


def no_heart(predict: Predict, rng, cutoff=0.5, normal="NORM", repeats=50, fs=500.0) -> list[dict]:
    """Feed the model signals that contain no heartbeat and count the diseases it reports."""
    rows = []
    for name, make in NO_HEART.items():
        refused = wrong = 0
        named: dict[str, int] = {}
        for _ in range(repeats):
            answer = ask(predict, make(rng, int(10 * fs), fs), fs)
            if answer is None:
                refused += 1
                continue
            found = _findings(answer, cutoff, normal)
            wrong += bool(found)
            for k in found:
                named[k] = named.get(k, 0) + 1
        most = max(sorted(named), key=named.get) if named else ""
        rows.append(
            {"signal": name, "tested": repeats, "refused": refused, "disease_reported": wrong, "most_common": most}
        )
    return rows


def damaged(
    predict: Predict, rng, data: Dataset | None, cutoff=0.5, normal="NORM", limit=100
) -> tuple[list[dict], str]:
    """Damage readable recordings and count how often the findings change."""
    if data is None:
        clean = [(synthetic_ecg(rng, irregular=bool(i % 2)), 500.0) for i in range(min(limit, 40))]
    else:
        pick = np.sort(rng.permutation(len(data.paths))[:limit])
        clean = [(read_signal(data.paths[i]), float(data.fs[i])) for i in pick]
    base = []
    for x, fs in clean:
        answer = ask(predict, x, fs)
        if answer is not None:
            base.append((x, fs, _findings(answer, cutoff, normal)))
    rows = []
    for name, hurt in DAMAGE.items():
        refused = changed = 0
        for x, fs, before in base:
            answer = ask(predict, hurt(x, rng, fs), fs)
            if answer is None:
                refused += 1
            elif _findings(answer, cutoff, normal) != before:
                changed += 1
        rows.append({"damage": name, "tested": len(base), "refused": refused, "changed": changed})
    return rows, "made-up ECGs" if data is None else "your recordings"


def _rates(y: np.ndarray, flagged: np.ndarray) -> dict:
    cases, others = int(y.sum()), int((~y).sum())
    found, cleared = int((flagged & y).sum()), int((~flagged & ~y).sum())
    return {
        "cases": cases,
        "others": others,
        "sensitivity": found / cases,
        "sensitivity_ci": metrics.wilson(found, cases),
        "specificity": cleared / others,
        "specificity_ci": metrics.wilson(cleared, others),
    }


def _enough(y: np.ndarray) -> bool:
    return min(int(y.sum()), int((~y).sum())) >= MIN_CASES


def local(predict: Predict, data: Dataset, rng, cutoff=0.5, target=0.9) -> list[dict]:
    """Compare the model with the local readings, one finding at a time."""
    answers = [ask(predict, read_signal(p), float(fs)) for p, fs in zip(data.paths, data.fs)]
    read = np.array([a is not None for a in answers])
    rows = []
    for name, label in data.labels.items():
        known = ~np.isnan(label)
        use = known & read
        row = {
            "finding": name,
            "refused": int((known & ~read).sum()),
            "refused_cases": int((~read & (label == 1)).sum()),
        }
        reported = [name in answers[i] for i in np.flatnonzero(use)]
        if not any(reported):
            rows.append({**row, "status": "the model gave no answer for this finding"})
            continue
        if not all(reported):
            raise ValueError(f"the model reported {name} for some recordings and not for others")
        y = label[use] == 1
        score = np.array([answers[i][name] for i in np.flatnonzero(use)])
        row.update(cases=int(y.sum()), others=int((~y).sum()))
        if not _enough(y):
            rows.append({**row, "status": f"too few to judge (needs {MIN_CASES} with it and {MIN_CASES} without)"})
            continue
        row.update(_rates(y, score >= cutoff), status="measured")
        row["auc"], row["auc_ci"] = metrics.auc(y, score), metrics.auc_interval(y, score, rng)
        sex = data.sex[use]
        row["by_sex"] = {
            s: _rates(y[sex == s], score[sex == s] >= cutoff)
            for s in sorted(set(sex.tolist()) - {""})
            if _enough(y[sex == s])
        }
        row["local_cutoff"] = _local_cutoff(y, score, rng, target)
        rows.append(row)
    return rows


def _local_cutoff(y: np.ndarray, score: np.ndarray, rng, target: float) -> dict | None:
    """Choose a cut-off on one random half and test it once on the other half."""
    half = np.zeros(len(y), dtype=bool)
    for group in (np.flatnonzero(y), np.flatnonzero(~y)):
        half[rng.permutation(group)[: len(group) // 2]] = True
    if not _enough(y[half]) or not _enough(y[~half]):
        return None
    cut = metrics.cutoff_for_sensitivity(y[half], score[half], target)
    return {"cutoff": cut, **_rates(y[~half], score[~half] >= cut)}
