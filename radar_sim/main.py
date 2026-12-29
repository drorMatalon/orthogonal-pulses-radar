# Runs the pulse radar on a test use case and plots the TX signal, the sent pulses, the fast-slow time map and the range-Doppler map.

# =========================================
# Imports and defines
# =========================================
import argparse
import glob
import os

import numpy as np
import matplotlib.pyplot as plt

from lib.common_functions import load_config
from lib.target_generator import calculate_target_location_over_time, calculate_target_start_state, calculate_received_signal
from lib.pulse_radar import pulse_radar
from lib.support.signals import add_noise
from lib.support.plot import plot_tx_signal, plot_pulse, plot_fast_slow_time_map, plot_range_doppler, plot_regular_max_range, plot_real_targets
from lib.support.report import print_title, print_radar_limits, print_targets_table

base_dir = os.path.dirname(os.path.abspath(__file__))
radar_cfg_path = os.path.join(base_dir, "config", "pulse_radar_cfg.json")

# =========================================
# Main
# =========================================
def main():
    args = parse_arguments()
    use_case_path = find_use_case_file(args.use_case)
    use_case_name = os.path.splitext(os.path.basename(use_case_path))[0]
    radar_cfg = load_config(radar_cfg_path)
    use_case = load_config(use_case_path)
    pulse_type = radar_cfg["pulse"]["type"]
    use_orthogonal_pulses = radar_cfg["pulse"]["use_orthogonal_pulses"]
    radar_mode = "orthogonal" if use_orthogonal_pulses else "regular"
    run_title = f"Pulse radar, {radar_mode} {pulse_type} pulses, {use_case_name}"
    snr_db = float(use_case["snr_db"])
    max_range_m = float(radar_cfg["plot"]["max_range_m"])
    dynamic_range_db = float(radar_cfg["plot"]["dynamic_range_db"])

    radar = pulse_radar(radar_cfg)
    regular_range_m, radar_range_m, max_velocity_mps = radar.get_unambiguous_limits()
    targets = [calculate_target_start_state(target_cfg, radar_cfg) for target_cfg in use_case["targets"]]
    print_title(run_title)
    print_radar_limits(regular_range_m, radar_range_m, max_velocity_mps, use_orthogonal_pulses)
    print_targets_table(targets, regular_range_m, radar_range_m, max_velocity_mps, use_orthogonal_pulses)

    tx_signal = radar.generate_tx()
    time_axis = np.arange(len(tx_signal)) * radar.sampling_period_s
    rx_signal = np.zeros(len(tx_signal), dtype = complex)
    for target_cfg in use_case["targets"]:
        target_location = calculate_target_location_over_time(target_cfg, time_axis)
        amplitude = float(target_cfg.get("amplitude", 1))
        rx_signal += amplitude * calculate_received_signal(tx_signal, target_location, radar_cfg)
    rx_signal = add_noise(rx_signal, snr_db)
    radar.recieve(rx_signal)

    fast_time_bins_s, slow_time_bins_s = radar.get_fast_slow_time_bins()
    range_bins_m, velocity_bins_mps = radar.get_range_doppler_bins()
    figure = plt.figure(figsize = (17, 9))
    figure.suptitle(run_title)
    range_doppler_maps = [("Range-Doppler map", radar.range_doppler_map)]
    if radar.use_leakage_removal:
        range_doppler_maps.append(("Range-Doppler map, leakage removed", radar.clean_range_doppler_map))
    grid = figure.add_gridspec(2, 6)
    top_width = 6 // (1 + len(radar.pulses))
    bottom_width = 6 // (1 + len(range_doppler_maps))

    tx_ax = figure.add_subplot(grid[0, :top_width])
    plot_tx_signal(tx_ax, tx_signal, fast_time_bins_s, "TX signal")
    for pulse_index, pulse in enumerate(radar.pulses):
        first_column = top_width * (pulse_index + 1)
        pulse_ax = figure.add_subplot(grid[0, first_column:first_column + top_width])
        plot_pulse(pulse_ax, pulse, radar.sampling_period_s, f"Pulse {'AB'[pulse_index]}")
    fast_slow_ax = figure.add_subplot(grid[1, :bottom_width])
    plot_fast_slow_time_map(fast_slow_ax, radar.fast_slow_time_map, fast_time_bins_s, slow_time_bins_s, "Fast-slow time map")
    for map_index, (title, range_doppler_map) in enumerate(range_doppler_maps):
        first_column = bottom_width * (map_index + 1)
        range_doppler_ax = figure.add_subplot(grid[1, first_column:first_column + bottom_width])
        plot_range_doppler(range_doppler_ax, range_doppler_map, range_bins_m, velocity_bins_mps, title, max_range_m, dynamic_range_db)
        plot_real_targets(range_doppler_ax, targets)
        if use_orthogonal_pulses:
            plot_regular_max_range(range_doppler_ax, regular_range_m)
    figure.tight_layout()
    plt.show()

def parse_arguments():
    """Read the use case index from the command line."""
    parser = argparse.ArgumentParser(description = "Simulate a pulse radar on a test use case.")
    parser.add_argument("--use_case", type = int, default = 3, help = "index of the file test/vec_<index>_<description>.json")
    return parser.parse_args()

def find_use_case_file(use_case_index):
    """Find the test file by its index, so the description in the file name does not need to be typed."""
    test_dir = os.path.join(base_dir, "test")
    matches = glob.glob(f"vec_{use_case_index}_*.json", root_dir = test_dir)
    if len(matches) != 1:
        available = sorted(glob.glob("vec_*.json", root_dir = test_dir))
        raise SystemExit(f"Found {len(matches)} files for use case {use_case_index}, expected 1. Available files: {', '.join(available)}")
    return os.path.join(test_dir, matches[0])

if __name__ == "__main__":
    main()
