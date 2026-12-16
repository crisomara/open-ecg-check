"""How the kit talks to a model.

A model is any Python function ``predict(signal, fs)``:

* ``signal`` is a float array of shape (12, samples) in millivolts, leads in the order of ``LEADS``;
* ``fs`` is the sampling rate in Hz;
* it returns a dict of finding name to probability (0 to 1), for example ``{"AFIB": 0.91, "MI": 0.02}``;
* it raises ``Refused`` if it will not read the recording.
"""

from __future__ import annotations

import importlib
import importlib.util
import math
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np

LEADS = ("I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6")
Predict = Callable[[np.ndarray, float], dict]


class Refused(Exception):
    """Raised by a model that declines to read a recording."""


def load_model(spec: str) -> Predict:
    """Load ``path/to/file.py:function`` or ``package.module:function``."""
    target, sep, name = spec.rpartition(":")
    if not sep or not target or not name:
        raise ValueError(f"model must look like file.py:function or module:function, got {spec!r}")
    if target.endswith(".py"):
        path = Path(target).resolve()
        if not path.is_file():
            raise FileNotFoundError(path)
        module_spec = importlib.util.spec_from_file_location(path.stem, path)
        module = importlib.util.module_from_spec(module_spec)
        sys.modules[path.stem] = module
        module_spec.loader.exec_module(module)
    else:
        module = importlib.import_module(target)
    predict = getattr(module, name)
    if not callable(predict):
        raise TypeError(f"{spec} is not a function")
    return predict


def ask(predict: Predict, signal: np.ndarray, fs: float) -> dict[str, float] | None:
    """Run the model on a copy of one recording. Returns None when the model refuses it."""
    try:
        answer = predict(np.array(signal, dtype=float, copy=True), fs)
    except Refused:
        return None
    if not isinstance(answer, dict) or not answer:
        raise ValueError("the model must return a non-empty dict of finding name to probability")
    out = {str(k): float(v) for k, v in answer.items()}
    for name, p in out.items():
        if not math.isfinite(p) or not 0.0 <= p <= 1.0:
            raise ValueError(f"the model returned {p} for {name}; probabilities must be between 0 and 1")
    return out
