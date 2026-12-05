# Runs the pulse radar on a test use case and plots the TX signal, the fast-slow time map and the range-Doppler map.

# =========================================
# Imports and defines
# =========================================
import argparse
import os

import numpy as np
import matplotlib.pyplot as plt

from lib.common_functions import load_config
from lib.target_generator import calculate_target_location_over_time, calculate_received_signal
from lib.pulse_radar import pulse_radar
from lib.support.signals import add_noise
from lib.support.plot import plot_tx_signal, plot_fast_slow_time_map, plot_range_doppler

base_dir = os.path.dirname(os.path.abspath(__file__))
radar_cfg_path = os.path.join(base_dir, "config", "pulse_radar_cfg.json")

# =========================================
# Main
# =========================================
def main():
    args = parse_arguments()
    use_case_path = os.path.join(base_dir, "test", f"use_case_{args.use_case}.json")
    radar_cfg = load_config(radar_cfg_path)
    use_case = load_config(use_case_path)
    snr_db = float(use_case["snr_db"])
    max_range_m = float(radar_cfg["plot"]["max_range_m"])
    dynamic_range_db = float(radar_cfg["plot"]["dynamic_range_db"])

    radar = pulse_radar(radar_cfg)
    tx_signal = radar.generate_tx()
    time_axis = np.arange(len(tx_signal)) * radar.sampling_period_s
    rx_signal = np.zeros(len(tx_signal), dtype = complex)
    for target_cfg in use_case["targets"]:
        target_location = calculate_target_location_over_time(target_cfg, time_axis)
        rx_signal += calculate_received_signal(tx_signal, target_location, radar_cfg)
    rx_signal = add_noise(rx_signal, snr_db)
    radar.recieve(rx_signal)

    fast_time_bins_s, slow_time_bins_s = radar.get_fast_slow_time_bins()
    range_bins_m, velocity_bins_mps = radar.get_range_doppler_bins()
    figure = plt.figure(figsize = (14, 9))
    figure.suptitle(f"Pulse radar, use case {args.use_case}")
    tx_ax = figure.add_subplot(2, 1, 1)
    fast_slow_ax = figure.add_subplot(2, 2, 3)
    range_doppler_ax = figure.add_subplot(2, 2, 4)
    plot_tx_signal(tx_ax, tx_signal, fast_time_bins_s, "TX signal")
    plot_fast_slow_time_map(fast_slow_ax, radar.fast_slow_time_map, fast_time_bins_s, slow_time_bins_s, "Fast-slow time map")
    plot_range_doppler(range_doppler_ax, radar.range_doppler_map, range_bins_m, velocity_bins_mps, "Range-Doppler map", max_range_m, dynamic_range_db)
    figure.tight_layout()
    plt.show()

def parse_arguments():
    """Read the use case number from the command line."""
    parser = argparse.ArgumentParser(description = "Simulate a pulse radar on a test use case.")
    parser.add_argument("--use_case", type = int, default = 1, help = "number of the file test/use_case_<number>.json")
    return parser.parse_args()

if __name__ == "__main__":
    main()
