# Pulse radar simulation: transmit pulses (two alternating orthogonal ones, or one repeated), receive echoes, build the range-Doppler map.

# =========================================
# Imports and defines
# =========================================
import numpy as np

from lib.common_functions import create_window, light_speed
from lib.leakage_removal import remove_leakage
from lib.support.signals import create_chirp, create_hadamard_pulse

# =========================================
# Classes and functions
# =========================================
class pulse_radar:
    def __init__(self, cfg):
        self.cfg = cfg
        radar_cfg = cfg["radar"]
        self.carrier_freq_hz = float(radar_cfg["carrier_freq_hz"])
        self.pulse_width_s = float(radar_cfg["Tp_s"])
        self.pri_s = float(radar_cfg["Tr_s"])
        self.sampling_period_s = float(radar_cfg["Ts_s"])
        self.n_pulses = int(radar_cfg["n_pulses"])
        self.tx_power_w = float(radar_cfg["tx_power_w"])
        self.window = cfg["processing"]["window"]
        self.samples_per_pri = int(round(self.pri_s / self.sampling_period_s))
        self.pulses = self.create_pulse_pair()
        if not cfg["pulse"]["use_orthogonal_pulses"]:
            self.pulses = self.pulses[:1]
        self.leakage_removal_cfg = cfg["processing"]["leakage_removal"]
        self.use_leakage_removal = self.leakage_removal_cfg["enabled"] and len(self.pulses) == 2
        self.slots_per_row = len(self.pulses)
        self.samples_per_row = self.slots_per_row * self.samples_per_pri

    def create_pulse_pair(self):
        """Create the two orthogonal pulses of the type in the config: up and down chirp, or two Hadamard rows."""
        pulse_cfg = self.cfg["pulse"]
        pulse_type = pulse_cfg["type"]
        if pulse_type == "hadamard":
            matrix_size = int(pulse_cfg["hadamard_matrix_size"])
            row_a = int(pulse_cfg["hadamard_row_a"])
            row_b = int(pulse_cfg["hadamard_row_b"])
            pulse_a = create_hadamard_pulse(matrix_size, row_a, self.pulse_width_s, self.sampling_period_s)
            pulse_b = create_hadamard_pulse(matrix_size, row_b, self.pulse_width_s, self.sampling_period_s)
        elif pulse_type == "chirp":
            bandwidth_hz = float(pulse_cfg["bandwidth_hz"])
            pulse_a = create_chirp(bandwidth_hz, self.pulse_width_s, self.sampling_period_s)
            pulse_b = np.conj(pulse_a)
        else:
            raise ValueError(f"Unknown pulse type {pulse_type}, use chirp or hadamard")
        amplitude = np.sqrt(self.tx_power_w)
        return [amplitude * pulse_a, amplitude * pulse_b]

    def generate_tx(self):
        """Generate the transmit signal: one pulse at the start of every PRI, A, B, A, B... (or A, A, A... in the regular radar).
        With orthogonal pulses one silent PRI is added at the end, so the far echoes of the last pulse are also received."""
        n_slots = self.n_pulses + self.slots_per_row - 1
        tx_signal = np.zeros(n_slots * self.samples_per_pri, dtype = complex)
        for pulse_index in range(self.n_pulses):
            pulse = self.pulses[pulse_index % len(self.pulses)]
            start = pulse_index * self.samples_per_pri
            tx_signal[start:start + len(pulse)] = pulse
        return tx_signal

    def recieve(self, rx_signal):
        """Receive the echoes from the targets; the results are kept in self.fast_slow_time_map, self.range_doppler_map and self.clean_range_doppler_map.
        The leakage removal needs a second matched filter with the opposite pulses, so it only works with orthogonal pulses."""
        self.built_fast_slow_time_map(rx_signal)
        self.range_doppler_map = self.built_range_doppler_map(self.pulses)
        self.clean_range_doppler_map = self.range_doppler_map
        if self.use_leakage_removal:
            opposite_map = self.built_range_doppler_map(self.pulses[::-1])
            self.clean_range_doppler_map = remove_leakage(self.range_doppler_map, opposite_map, self.leakage_removal_cfg)

    def built_fast_slow_time_map(self, rx_signal):
        """Build one row per pulse (slow time), one column per sample (fast time).
        With orthogonal pulses a row holds the PRI of its pulse and the next one. The rows overlap (0 1, 1 2, 2 3...),
        so the range doubles while the time between rows stays one PRI. In the regular radar a row is one PRI."""
        self.fast_slow_time_map = np.zeros((self.n_pulses, self.samples_per_row), dtype = complex)
        for pulse_index in range(self.n_pulses):
            start = pulse_index * self.samples_per_pri
            self.fast_slow_time_map[pulse_index] = rx_signal[start:start + self.samples_per_row]

    def built_range_doppler_map(self, row_pulses):
        """Pulse-compress each row with the matched filter of its pulse in row_pulses (used in turns), then window and FFT across pulses.
        Both pulses have the same energy and a real positive matched filter peak, so rows A and B need no alignment
        before the FFT; fftshift puts zero Doppler in the center row."""
        compressed_map = np.zeros_like(self.fast_slow_time_map)
        for pulse_index in range(self.n_pulses):
            pulse_spectrum = np.fft.fft(row_pulses[pulse_index % len(row_pulses)], self.samples_per_row)
            echo_spectrum = np.fft.fft(self.fast_slow_time_map[pulse_index])
            compressed_map[pulse_index] = np.fft.ifft(echo_spectrum * np.conj(pulse_spectrum))
        slow_time_window = create_window(self.window, self.n_pulses)
        windowed_map = compressed_map * slow_time_window[:, None]
        return np.fft.fftshift(np.fft.fft(windowed_map, axis = 0), axes = 0)

    def get_fast_slow_time_bins(self):
        """Return the fast time (s, inside one map row) and slow time (s, start of each pulse) of the fast-slow time map."""
        fast_time_bins_s = np.arange(self.samples_per_row) * self.sampling_period_s
        slow_time_bins_s = np.arange(self.n_pulses) * self.pri_s
        return fast_time_bins_s, slow_time_bins_s

    def get_unambiguous_limits(self):
        """Return the max range of a regular radar (m), the max range of this radar (m) and the max velocity (m/s).
        The regular range is one PRI of delay, and orthogonal pulses multiply it by the number of slots in a map row.
        The velocity limit is where the phase moves half a cycle between pulses, for a target closing in or moving away."""
        wavelength = light_speed / self.carrier_freq_hz
        regular_range_m = light_speed * self.pri_s / 2
        radar_range_m = self.slots_per_row * regular_range_m
        max_velocity_mps = wavelength / (4 * self.pri_s)
        return regular_range_m, radar_range_m, max_velocity_mps

    def get_range_doppler_bins(self):
        """Return the range (m) and velocity (m/s) of every column and row of the range-Doppler map.

        Range bin n is a delay of n samples, so the range is n * c * Ts / 2. Doppler bins come from fftfreq (zero first, then positive, then negative), so fftshift puts them in the same order as the map rows."""
        range_bins = np.arange(self.samples_per_row) * light_speed * self.sampling_period_s / 2
        doppler_freq = np.fft.fftshift(np.fft.fftfreq(self.n_pulses, self.pri_s))
        wavelength = light_speed / self.carrier_freq_hz
        velocity_bins = doppler_freq * wavelength / 2
        return range_bins, velocity_bins
