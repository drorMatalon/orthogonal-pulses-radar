# Checks how orthogonal two pulse families (up/down chirps, Hadamard codes) stay over delay and Doppler,
# using 3D plots of each pulse against itself (baseline) and against its orthogonal pair.

# =========================================
# Imports and defines
# =========================================
import json
import os

import numpy as np
import matplotlib.pyplot as plt
from scipy.linalg import hadamard

base_dir = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(base_dir, "config", "parameters.json")
min_shown_db = -40

# =========================================
# Configuration
# =========================================
def load_config(path):
    """Read the JSON config file into a dict."""
    with open(path, "r") as file:
        return json.load(file)

def validate_config(cfg):
    """Stop with a clear message if the values do not fit: chirp bandwidth above the sample rate, matrix size
    not a power of 2, rows outside the matrix, or a chip that is not a whole number of samples."""
    pulse_width_s = float(cfg["pulse"]["pulse_width_s"])
    sampling_period_s = float(cfg["pulse"]["Ts_s"])
    bandwidth_hz = float(cfg["chirp"]["bandwidth_hz"])
    matrix_size = int(cfg["hadamard"]["matrix_size"])
    row_a = int(cfg["hadamard"]["row_a"])
    row_b = int(cfg["hadamard"]["row_b"])
    samples_per_chip = pulse_width_s / sampling_period_s / matrix_size

    if bandwidth_hz >= 1 / sampling_period_s:
        raise ValueError(f"Chirp bandwidth {bandwidth_hz:g} Hz must be below the sample rate {1 / sampling_period_s:g} Hz")
    if matrix_size < 2 or not np.log2(matrix_size).is_integer():
        raise ValueError(f"Hadamard matrix size {matrix_size} must be a power of 2")
    for row in [row_a, row_b]:
        if row < 0 or row >= matrix_size:
            raise ValueError(f"Hadamard row {row} must be between 0 and {matrix_size - 1}")
    if round(samples_per_chip) < 1 or not np.isclose(samples_per_chip, round(samples_per_chip)):
        raise ValueError(f"A chip is {samples_per_chip:g} samples, it must be a whole number: change pulse_width_s, Ts_s or matrix_size")

# =========================================
# Signals
# =========================================
def create_chirp_pair(cfg):
    """Create two complex baseband LFM pulses over the same band: one rising in frequency, one falling."""
    pulse_width_s = float(cfg["pulse"]["pulse_width_s"])
    sampling_period_s = float(cfg["pulse"]["Ts_s"])
    bandwidth_hz = float(cfg["chirp"]["bandwidth_hz"])

    n_samples = int(round(pulse_width_s / sampling_period_s))
    time = np.arange(n_samples) * sampling_period_s
    chirp_rate = bandwidth_hz / pulse_width_s
    up_phase = np.pi * chirp_rate * time ** 2 - np.pi * bandwidth_hz * time
    up_chirp = np.exp(1j * up_phase)
    down_chirp = np.exp(-1j * up_phase)
    return up_chirp, down_chirp

def create_hadamard_pair(cfg):
    """Create two binary phase coded baseband pulses from the two Hadamard matrix rows chosen in the config.
    Every +1 / -1 becomes a phase of 0 / pi in exp(j * phase), held for one chip."""
    pulse_width_s = float(cfg["pulse"]["pulse_width_s"])
    sampling_period_s = float(cfg["pulse"]["Ts_s"])
    matrix_size = int(cfg["hadamard"]["matrix_size"])
    row_a = int(cfg["hadamard"]["row_a"])
    row_b = int(cfg["hadamard"]["row_b"])

    samples_per_chip = int(round(pulse_width_s / sampling_period_s / matrix_size))
    matrix = hadamard(matrix_size)
    chip_phases = np.where(matrix == 1, 0, np.pi)
    pulse_a = np.exp(1j * np.repeat(chip_phases[row_a], samples_per_chip))
    pulse_b = np.exp(1j * np.repeat(chip_phases[row_b], samples_per_chip))
    return pulse_a, pulse_b

# =========================================
# Ambiguity
# =========================================
def calculate_ambiguity(pulse_a, pulse_b, doppler_bins_hz, sampling_period_s):
    """Shift pulse A by each Doppler and correlate it with pulse B over all delays. The same pulse twice gives the baseline.
    Normalized by the pulse energy, so 1 means the pulses look the same and 0 means they are orthogonal."""
    n_samples = len(pulse_a)
    time = np.arange(n_samples) * sampling_period_s
    energy = np.sqrt(np.sum(np.abs(pulse_a) ** 2) * np.sum(np.abs(pulse_b) ** 2))
    ambiguity = np.zeros((len(doppler_bins_hz), 2 * n_samples - 1))
    for doppler_index, doppler_hz in enumerate(doppler_bins_hz):
        shifted_pulse = pulse_a * np.exp(1j * 2 * np.pi * doppler_hz * time)
        correlation = np.correlate(shifted_pulse, pulse_b, mode = "full")
        ambiguity[doppler_index] = np.abs(correlation) / energy
    return ambiguity

# =========================================
# Plot
# =========================================
def plot_ambiguity(ax, ambiguity, delay_bins_s, doppler_bins_hz, title):
    """Show one ambiguity as a 3D surface: delay on x, Doppler on y, ambiguity power in dB on z.
    The dB scale makes the weak leakage visible. Values below min_shown_db are drawn at min_shown_db,
    and the z axis is the same in all four subplots, so they can be compared by eye."""
    ambiguity_db = 10 * np.log10(ambiguity ** 2 + 1e-30)
    shown_ambiguity_db = np.maximum(ambiguity_db, min_shown_db)
    delay_grid_us, doppler_grid_khz = np.meshgrid(delay_bins_s * 1e6, doppler_bins_hz / 1e3)
    surface = ax.plot_surface(delay_grid_us, doppler_grid_khz, shown_ambiguity_db, cmap = "Blues", vmin = min_shown_db, vmax = 0, rstride = 1, cstride = 1)
    ax.set_zlim(min_shown_db, 0)
    ax.set_xlabel("Delay (us)")
    ax.set_ylabel("Doppler (kHz)")
    ax.set_zlabel("Ambiguity (dB)")
    ax.set_title(title)
    return surface

# =========================================
# Main
# =========================================
def main():
    """Load the config, create both pairs, and plot the 2 x 2 figure: one row per family,
    pulse A vs itself on the left and pulse A vs pulse B on the right."""
    cfg = load_config(config_path)
    validate_config(cfg)
    sampling_period_s = float(cfg["pulse"]["Ts_s"])
    max_doppler_hz = float(cfg["doppler"]["max_doppler_hz"])
    n_doppler_bins = int(cfg["doppler"]["n_doppler_bins"])
    row_a = int(cfg["hadamard"]["row_a"])
    row_b = int(cfg["hadamard"]["row_b"])

    up_chirp, down_chirp = create_chirp_pair(cfg)
    hadamard_a, hadamard_b = create_hadamard_pair(cfg)
    n_samples = len(up_chirp)
    delay_bins_s = np.arange(-(n_samples - 1), n_samples) * sampling_period_s
    doppler_bins_hz = np.linspace(-max_doppler_hz, max_doppler_hz, n_doppler_bins)

    cases = [
        ("Up chirp vs itself", up_chirp, up_chirp),
        ("Up chirp vs down chirp", up_chirp, down_chirp),
        (f"Hadamard row {row_a} vs itself", hadamard_a, hadamard_a),
        (f"Hadamard row {row_a} vs row {row_b}", hadamard_a, hadamard_b),
    ]
    figure = plt.figure(figsize = (14, 10), layout = "constrained")
    figure.suptitle("Ambiguity: baseline (left) and orthogonal pair (right)")
    axes = []
    for case_index, (title, pulse_a, pulse_b) in enumerate(cases):
        ambiguity = calculate_ambiguity(pulse_a, pulse_b, doppler_bins_hz, sampling_period_s)
        zero_doppler_index = np.argmin(np.abs(doppler_bins_hz))
        print(f"{title}: highest value {np.max(ambiguity):.2f}, at zero delay and Doppler {ambiguity[zero_doppler_index, n_samples - 1]:.2f}")
        ax = figure.add_subplot(2, 2, case_index + 1, projection = "3d")
        surface = plot_ambiguity(ax, ambiguity, delay_bins_s, doppler_bins_hz, title)
        axes.append(ax)
    figure.colorbar(surface, ax = axes, shrink = 0.6, label = "Ambiguity power (dB), 0 dB = same pulse, lower = more orthogonal")
    plt.show()

if __name__ == "__main__":
    main()
