"""Write a folder of made-up ECGs, so the kit can be tried without patient data."""

import csv
import sys
from pathlib import Path

import numpy as np

from open_ecg_check.signals import synthetic_ecg


def main(folder="demo-data", n=160, seed=1):
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    with (out / "labels.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "fs", "sex", "AFIB"])
        for i in range(n):
            irregular = i % 2 == 0
            np.save(out / f"ecg{i:03d}.npy", synthetic_ecg(rng, irregular=irregular).astype("float32"))
            w.writerow([f"ecg{i:03d}.npy", 500, "F" if i % 4 < 2 else "M", int(irregular)])
    print(f"{n} made-up ECGs in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
