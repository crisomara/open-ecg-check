"""Command line: ``open-ecg-check --model file.py:predict [--data folder] [--out report]``."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from . import __version__, checks, data, report
from .model import load_model


def run(model: str, folder: str | None, cutoff=0.5, normal="NORM", seed=0, repeats=50, target=0.9) -> dict:
    predict = load_model(model)
    dataset = data.load(folder) if folder else None
    streams = [np.random.default_rng([seed, i]) for i in range(3)]
    hurt, source = checks.damaged(predict, streams[1], dataset, cutoff, normal)
    return {
        "model": model.replace("\\", "/").rsplit("/", 1)[-1],
        "cutoff": cutoff,
        "seed": seed,
        "target": target,
        "version": __version__,
        "no_heart": checks.no_heart(predict, streams[0], cutoff, normal, repeats),
        "damaged": hurt,
        "damaged_source": source,
        "local": checks.local(predict, dataset, streams[2], cutoff, target) if dataset else None,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="open-ecg-check", description="Test an ECG model on your own recordings.")
    p.add_argument("--model", required=True, help="file.py:function or module:function")
    p.add_argument("--data", help="folder with labels.csv and the recordings; leave out for the stress tests only")
    p.add_argument("--out", default="ecg-check-report", help="name of the report, without an extension")
    p.add_argument("--cutoff", type=float, default=0.5, help="probability at which the model reports a finding")
    p.add_argument("--normal", default="NORM", help="the name your model uses for a normal ECG")
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)
    if not 0 < a.cutoff < 1:
        p.error("--cutoff must be between 0 and 1")
    result = run(a.model, a.data, a.cutoff, a.normal, a.seed)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    page = out.parent / (out.name + ".html")
    page.write_text(report.render(result), encoding="utf-8")
    (out.parent / (out.name + ".json")).write_text(json.dumps(result, indent=1), encoding="utf-8")
    for line in report.warnings(result) or ["No warning was triggered."]:
        print("-", line)
    print(f"Report: {page}")
    return 0
