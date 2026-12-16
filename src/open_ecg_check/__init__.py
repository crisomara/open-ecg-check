"""Open ECG Check: test any ECG model on your own recordings before you trust it."""

from .model import Refused, load_model

__version__ = "0.1.0"
__all__ = ["Refused", "__version__", "load_model"]
