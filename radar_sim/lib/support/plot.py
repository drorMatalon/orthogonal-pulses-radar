# Plots for the radar simulation results.

# =========================================
# Imports and defines
# =========================================
import numpy as np

periods_to_show = 3

# =========================================
# Classes and functions
# =========================================
def plot_tx_signal(ax, tx_signal, fast_time_bins_s, title):
    """Show the first few pulse periods of the TX signal."""
    samples_per_period = len(fast_time_bins_s)
    sampling_period_s = fast_time_bins_s[1] - fast_time_bins_s[0]
    n_samples = periods_to_show * samples_per_period
    shown_signal = tx_signal[:n_samples]
    time_us = np.arange(n_samples) * sampling_period_s * 1e6
    ax.plot(time_us, shown_signal.real, label = "real")
    ax.plot(time_us, np.abs(shown_signal), "--", label = "magnitude")
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("Amplitude")
    ax.set_title(title)
    ax.legend(loc = "upper right")

def plot_fast_slow_time_map(ax, fast_slow_time_map, fast_time_bins_s, slow_time_bins_s, title):
    """Show the real part of the fast-slow time map: fast time (inside one pulse period) on x, slow time (pulse number) on y."""
    extent = [fast_time_bins_s[0] * 1e6, fast_time_bins_s[-1] * 1e6, slow_time_bins_s[0] * 1e3, slow_time_bins_s[-1] * 1e3]
    image = ax.imshow(fast_slow_time_map.real, origin = "lower", aspect = "auto", extent = extent)
    ax.figure.colorbar(image, ax = ax, label = "Amplitude")
    ax.set_xlabel("Fast time (us)")
    ax.set_ylabel("Slow time (ms)")
    ax.set_title(title)

def plot_range_doppler(ax, range_doppler_map, range_bins_m, velocity_bins_mps, title, max_range_m, dynamic_range_db):
    """Show the range-Doppler map in dB below its peak, with range (m) on x and radial velocity (m/s) on y.
    A positive velocity is a target coming closer, since that gives a positive Doppler frequency."""
    magnitude_db = 20 * np.log10(np.abs(range_doppler_map) + 1e-30)
    magnitude_db = magnitude_db - np.max(magnitude_db)
    mesh = ax.pcolormesh(range_bins_m, velocity_bins_mps, magnitude_db, shading = "auto", vmin = -dynamic_range_db, vmax = 0)
    ax.figure.colorbar(mesh, ax = ax, label = "dB below peak")
    ax.set_xlim(0, max_range_m)
    ax.set_xlabel("Range (m)")
    ax.set_ylabel("Radial velocity (m/s), + = closing in")
    ax.set_title(title)
