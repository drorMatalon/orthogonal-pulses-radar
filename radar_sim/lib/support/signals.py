# Basic signal building blocks for the pulse radar simulation.

# =========================================
# Imports and defines
# =========================================
import numpy as np
from scipy.linalg import hadamard

noise_seed = 0

# =========================================
# Classes and functions
# =========================================
def create_chirp(bandwidth_hz, duration_s, sampling_period_s):
    """Create a complex baseband linear chirp sweeping -B/2 to +B/2, sampled every Ts (B must be below 1/Ts)."""
    n_samples = int(round(duration_s / sampling_period_s))
    time = np.arange(n_samples) * sampling_period_s
    chirp_rate = bandwidth_hz / duration_s
    phase = np.pi * chirp_rate * time ** 2 - np.pi * bandwidth_hz * time
    return np.exp(1j * phase)

def create_hadamard_pulse(matrix_size, row, duration_s, sampling_period_s):
    """Create a binary phase coded pulse from one Hadamard matrix row: every +1 / -1 is held for one chip.
    A chip must be a whole number of samples, otherwise the code does not fit the pulse length."""
    samples_per_chip = duration_s / sampling_period_s / matrix_size
    if round(samples_per_chip) < 1 or not np.isclose(samples_per_chip, round(samples_per_chip)):
        raise ValueError(f"A chip is {samples_per_chip:g} samples, it must be a whole number: change Tp_s, Ts_s or hadamard_matrix_size")
    code = hadamard(matrix_size)[row]
    return np.repeat(code, int(round(samples_per_chip))).astype(complex)

def add_noise(signal, snr_db):
    """Add complex white gaussian noise so the SNR is the average signal power over the noise power.
    The seed is fixed so every run gives the same picture."""
    signal_power = np.mean(np.abs(signal) ** 2)
    noise_power = signal_power / 10 ** (snr_db / 10)
    rng = np.random.default_rng(noise_seed)
    noise_real = rng.standard_normal(len(signal))
    noise_imag = rng.standard_normal(len(signal))
    noise = np.sqrt(noise_power / 2) * (noise_real + 1j * noise_imag)
    return signal + noise

def add_delay(signal, delay_samples):
    """Delay the signal by delay_samples, one value per sample (can be fractional and change over time).
    The value is read from the original signal by linear interpolation, and is zero before the signal starts."""
    sample_index = np.arange(len(signal))
    source_index = sample_index - delay_samples
    delayed_real = np.interp(source_index, sample_index, signal.real, left = 0, right = 0)
    delayed_imag = np.interp(source_index, sample_index, signal.imag, left = 0, right = 0)
    return delayed_real + 1j * delayed_imag
