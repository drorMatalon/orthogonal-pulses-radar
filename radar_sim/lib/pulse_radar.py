# Pulse radar simulation: transmit pulses, receive echoes, build the range-Doppler map.

# =========================================
# Imports and defines
# =========================================
import numpy as np

from lib.common_functions import create_window, light_speed
from lib.support.signals import create_chirp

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
        self.bandwidth_hz = float(cfg["pulse"]["bandwidth_hz"])
        self.window = cfg["processing"]["window"]
        self.samples_per_pri = int(round(self.pri_s / self.sampling_period_s))

    def generate_tx(self):
        """Generate the transmit signal: one chirp pulse followed by silence, repeated every PRI."""
        chirp = create_chirp(self.bandwidth_hz, self.pulse_width_s, self.sampling_period_s)
        pulse = np.sqrt(self.tx_power_w) * chirp
        pri = np.zeros(self.samples_per_pri, dtype = complex)
        pri[:len(pulse)] = pulse
        return np.tile(pri, self.n_pulses)

    def recieve(self, rx_signal):
        """Receive the echoes from the targets; the results are kept in self.fast_slow_time_map and self.range_doppler_map."""
        self.built_fast_slow_time_map(rx_signal)
        self.built_range_doppler_map()

    def built_fast_slow_time_map(self, rx_signal):
        """Cut the received stream into pulses: one row per pulse (slow time), one column per sample (fast time)."""
        self.fast_slow_time_map = rx_signal.reshape(self.n_pulses, self.samples_per_pri)

    def built_range_doppler_map(self):
        """Pulse-compress each row with the matched filter, then window and FFT across pulses; fftshift puts zero Doppler in the center row."""
        chirp = create_chirp(self.bandwidth_hz, self.pulse_width_s, self.sampling_period_s)
        pulse = np.sqrt(self.tx_power_w) * chirp
        pulse_spectrum = np.fft.fft(pulse, self.samples_per_pri)
        compressed_map = np.zeros_like(self.fast_slow_time_map)
        for pulse_index in range(self.n_pulses):
            echo_spectrum = np.fft.fft(self.fast_slow_time_map[pulse_index])
            compressed_map[pulse_index] = np.fft.ifft(echo_spectrum * np.conj(pulse_spectrum))
        slow_time_window = create_window(self.window, self.n_pulses)
        windowed_map = compressed_map * slow_time_window[:, None]
        self.range_doppler_map = np.fft.fftshift(np.fft.fft(windowed_map, axis = 0), axes = 0)

    def get_fast_slow_time_bins(self):
        """Return the fast time (s, inside one pulse period) and slow time (s, start of each pulse) of the fast-slow time map."""
        fast_time_bins_s = np.arange(self.samples_per_pri) * self.sampling_period_s
        slow_time_bins_s = np.arange(self.n_pulses) * self.pri_s
        return fast_time_bins_s, slow_time_bins_s

    def get_range_doppler_bins(self):
        """Return the range (m) and velocity (m/s) of every column and row of the range-Doppler map.

        Range bin n is a delay of n samples, so the range is n * c * Ts / 2. Doppler bins come from fftfreq (zero first, then positive, then negative), so fftshift puts them in the same order as the map rows."""
        range_bins = np.arange(self.samples_per_pri) * light_speed * self.sampling_period_s / 2
        doppler_freq = np.fft.fftshift(np.fft.fftfreq(self.n_pulses, self.pri_s))
        wavelength = light_speed / self.carrier_freq_hz
        velocity_bins = doppler_freq * wavelength / 2
        return range_bins, velocity_bins
