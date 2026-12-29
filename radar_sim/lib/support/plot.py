# Plots for the radar simulation results.

# =========================================
# Imports and defines
# =========================================
import numpy as np

rows_to_show = 2
max_range_cells = 300

# =========================================
# Classes and functions
# =========================================
def plot_tx_signal(ax, tx_signal, fast_time_bins_s, title):
    """Show the start of the TX signal: the length of a few map rows."""
    samples_per_row = len(fast_time_bins_s)
    sampling_period_s = fast_time_bins_s[1] - fast_time_bins_s[0]
    n_samples = rows_to_show * samples_per_row
    shown_signal = tx_signal[:n_samples]
    time_us = np.arange(n_samples) * sampling_period_s * 1e6
    ax.plot(time_us, shown_signal.real, label = "real")
    ax.plot(time_us, np.abs(shown_signal), "--", label = "magnitude")
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("Amplitude")
    ax.set_title(title)
    ax.legend(loc = "upper right")

def plot_pulse(ax, pulse, sampling_period_s, title):
    """Show the real and imaginary parts of one sent pulse.
    The up and down chirps have the same real part, only the sign of the imaginary part tells them apart."""
    time_us = np.arange(len(pulse)) * sampling_period_s * 1e6
    ax.plot(time_us, pulse.real, label = "real")
    ax.plot(time_us, pulse.imag, label = "imag")
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("Amplitude")
    ax.set_title(title)
    ax.legend(loc = "upper right")

def plot_fast_slow_time_map(ax, fast_slow_time_map, fast_time_bins_s, slow_time_bins_s, title):
    """Show the real part of the fast-slow time map: fast time (inside one map row) on x, slow time (pulse number) on y."""
    extent = [fast_time_bins_s[0] * 1e6, fast_time_bins_s[-1] * 1e6, slow_time_bins_s[0] * 1e3, slow_time_bins_s[-1] * 1e3]
    image = ax.imshow(fast_slow_time_map.real, origin = "lower", aspect = "auto", extent = extent)
    ax.figure.colorbar(image, ax = ax, label = "Amplitude")
    ax.set_xlabel("Fast time (us)")
    ax.set_ylabel("Slow time (ms)")
    ax.set_title(title)

def plot_range_doppler(ax, range_doppler_map, range_bins_m, velocity_bins_mps, title, max_range_m, dynamic_range_db):
    """Show the range-Doppler map in dB below its peak, with range (m) on x and radial velocity (m/s) on y.
    A positive velocity is a target coming closer, since that gives a positive Doppler frequency."""
    magnitude, range_cells_m = keep_strongest_range_bins(np.abs(range_doppler_map), range_bins_m, max_range_m)
    magnitude_db = 20 * np.log10(magnitude + 1e-30)
    magnitude_db = magnitude_db - np.max(magnitude_db)
    mesh = ax.pcolormesh(range_cells_m, velocity_bins_mps, magnitude_db, shading = "auto", vmin = -dynamic_range_db, vmax = 0)
    ax.figure.colorbar(mesh, ax = ax, label = "dB below peak")
    ax.set_xlim(0, min(max_range_m, range_bins_m[-1]))
    ax.set_xlabel("Range (m)")
    ax.set_ylabel("Radial velocity (m/s), + = closing in")
    ax.set_title(title)

def plot_regular_max_range(ax, regular_range_m):
    """Draw the max unambiguous range of a regular radar on the range-Doppler map as a dashed red line."""
    ax.axvline(regular_range_m, color = "red", linestyle = "--")
    ax.text(regular_range_m, 0, f"{regular_range_m / 1e3:.1f} km", color = "white", rotation = 90, ha = "right", va = "center", clip_on = True)

def plot_real_targets(ax, targets):
    """Mark the real start range and velocity of every target on the range-Doppler map with a red X.
    A target beyond the range axis is not shown."""
    ranges_m = [target["range_m"] for target in targets]
    velocities_mps = [target["closing_velocity_mps"] for target in targets]
    ax.plot(ranges_m, velocities_mps, "x", color = "red", markersize = 9, markeredgewidth = 1.5, label = "real target")
    ax.legend(loc = "upper right")

def keep_strongest_range_bins(magnitude, range_bins_m, max_range_m):
    """Join neighbouring range bins into one drawn cell and keep the strongest value in it.
    Without this, a sharp target peak can fall between screen pixels and look weaker than the wide leakage."""
    n_shown_bins = np.count_nonzero(range_bins_m <= max_range_m)
    bins_per_cell = int(np.ceil(n_shown_bins / max_range_cells))
    n_cells = int(np.ceil(n_shown_bins / bins_per_cell))
    cell_magnitude = np.zeros((magnitude.shape[0], n_cells))
    cell_range_m = np.zeros(n_cells)
    for cell in range(n_cells):
        bins = slice(cell * bins_per_cell, min((cell + 1) * bins_per_cell, n_shown_bins))
        cell_magnitude[:, cell] = np.max(magnitude[:, bins], axis = 1)
        cell_range_m[cell] = np.mean(range_bins_m[bins])
    return cell_magnitude, cell_range_m
