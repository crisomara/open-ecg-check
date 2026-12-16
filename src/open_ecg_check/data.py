"""Read a folder of local recordings. Nothing is copied, uploaded or written back."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Dataset:
    paths: list[Path]
    fs: np.ndarray
    labels: dict[str, np.ndarray]  # 1, 0, or NaN when the reader gave no answer
    sex: np.ndarray


def read_signal(path: Path) -> np.ndarray:
    """One recording as (12, samples) in millivolts, from .npy or .csv (one column or one row per lead)."""
    if path.suffix == ".npy":
        x = np.load(path, allow_pickle=False)
    elif path.suffix == ".csv":
        x = np.genfromtxt(path, delimiter=",")
        if x.ndim == 2 and np.isnan(x[0]).all():  # a header row
            x = x[1:]
    else:
        raise ValueError(f"{path.name}: use .npy or .csv")
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or 12 not in x.shape:
        raise ValueError(f"{path.name}: expected 12 leads, found shape {x.shape}")
    if x.shape[0] != 12:
        x = x.T
    if not np.isfinite(x).all():
        raise ValueError(f"{path.name}: contains missing values")
    return x


def load(folder: str | Path) -> Dataset:
    """Read ``labels.csv``: columns ``file``, ``fs``, optional ``sex``, then one per finding (1, 0 or blank)."""
    folder = Path(folder).resolve()
    with (folder / "labels.csv").open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("labels.csv has no rows")
    missing = {"file", "fs"} - set(rows[0])
    if missing:
        raise ValueError(f"labels.csv needs the column(s): {', '.join(sorted(missing))}")
    findings = [c for c in rows[0] if c and c not in ("file", "fs", "sex")]
    if not findings:
        raise ValueError("labels.csv has no finding columns")
    paths = []
    for row in rows:
        path = (folder / row["file"]).resolve()
        if folder not in path.parents or not path.is_file():
            raise FileNotFoundError(f"{row['file']} is not in {folder}")
        paths.append(path)
    if len(set(paths)) != len(paths):
        raise ValueError("labels.csv lists the same file twice")
    value = {"1": 1.0, "0": 0.0, "": np.nan}
    labels = {}
    for c in findings:
        answers = [(r[c] or "").strip() for r in rows]
        wrong = set(answers) - set(value)
        if wrong:
            raise ValueError(f"column {c}: use 1, 0 or blank, not {min(wrong)!r}")
        labels[c] = np.array([value[a] for a in answers])
    fs = np.array([float(r["fs"]) for r in rows])
    if not (fs > 0).all():
        raise ValueError("fs must be above 0")
    return Dataset(paths, fs, labels, np.array([(r.get("sex") or "").strip() for r in rows]))
