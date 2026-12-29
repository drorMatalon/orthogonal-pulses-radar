# Removes the ghosts, made by leakage between the two orthogonal pulses, from the range-Doppler map.

# =========================================
# Imports and defines
# =========================================
import numpy as np
from scipy.ndimage import maximum_filter

# =========================================
# Classes and functions
# =========================================
def remove_ghosts(range_doppler_map, opposite_map, removal_cfg):
    """Replace the ghost areas of the map with the noise level.
    A ghost is leakage from an echo of the other pulse, so near it the opposite map (matched filter with the opposite pulses)
    has a stronger peak than the map itself. Near a real target the map itself is stronger."""
    area_range_cells = int(removal_cfg["area_range_cells"])
    area_doppler_cells = int(removal_cfg["area_doppler_cells"])
    min_peak_above_noise_db = float(removal_cfg["min_peak_above_noise_db"])

    noise_level = np.median(np.abs(range_doppler_map))
    min_peak = noise_level * 10 ** (min_peak_above_noise_db / 20)
    map_peaks = find_nearby_peaks(np.abs(range_doppler_map), area_range_cells, area_doppler_cells)
    opposite_peaks = find_nearby_peaks(np.abs(opposite_map), area_range_cells, area_doppler_cells)
    opposite_peaks = add_half_doppler_axis_peaks(opposite_peaks)
    is_ghost = (opposite_peaks > map_peaks) & (opposite_peaks > min_peak)
    clean_map = range_doppler_map.copy()
    clean_map[is_ghost] = noise_level
    return clean_map

def find_nearby_peaks(magnitude, area_range_cells, area_doppler_cells):
    """Find for every cell the strongest value in the area around it, since the leakage is much wider than the peak that makes it.
    Both axes are cyclic because they come from FFTs, so the area wraps around the edges."""
    area_size = (2 * area_doppler_cells + 1, 2 * area_range_cells + 1)
    return maximum_filter(magnitude, size = area_size, mode = "wrap")

def add_half_doppler_axis_peaks(opposite_peaks):
    """Copy every opposite peak also to half of the Doppler axis away, keeping the stronger value.
    The leakage changes between A rows and B rows, so part of it appears there."""
    half_doppler_axis = opposite_peaks.shape[0] // 2
    shifted_peaks = np.roll(opposite_peaks, half_doppler_axis, axis = 0)
    return np.maximum(opposite_peaks, shifted_peaks)
