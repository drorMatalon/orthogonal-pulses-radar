# Shared helpers used by more than one module.

# =========================================
# Imports and defines
# =========================================
import json

import numpy as np

light_speed = 299792458.0

# =========================================
# Classes and functions
# =========================================
def load_config(path):
    """Read a JSON config file into a dict."""
    with open(path, "r") as file:
        return json.load(file)

def create_window(window_name, length):
    """Create the FFT window named in the config (hann or none)."""
    if window_name == "hann":
        return np.hanning(length)
    if window_name == "none":
        return np.ones(length)
    raise ValueError(f"Unknown window type {window_name}")
