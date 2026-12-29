# Moves a target over time and applies its delay and Doppler to the TX signal.

# =========================================
# Imports and defines
# =========================================
import numpy as np

from lib.common_functions import light_speed
from lib.support.signals import add_delay

# =========================================
# Classes and functions
# =========================================
def calculate_target_location_over_time(target_cfg, time_axis):
    """Calculate the target location at every time step from its initial location and velocity."""
    initial_location = target_cfg["location_m"]
    velocity = target_cfg["velocity_mps"]
    x = initial_location[0] + velocity[0] * time_axis
    y = initial_location[1] + velocity[1] * time_axis
    z = initial_location[2] + velocity[2] * time_axis
    return np.column_stack((x, y, z))

def calculate_target_start_state(target_cfg, radar_cfg):
    """Calculate the start range and radial velocity of a target as the radar sees it (positive when it closes in)."""
    location = np.array(target_cfg["location_m"], dtype = float)
    velocity = np.array(target_cfg["velocity_mps"], dtype = float)
    line_of_sight = location - np.array(radar_cfg["location"]["location_m"])
    range_m = np.sqrt(np.sum(line_of_sight ** 2))
    closing_velocity_mps = -np.sum(velocity * line_of_sight) / range_m
    return {"location_m": target_cfg["location_m"], "range_m": range_m, "closing_velocity_mps": closing_velocity_mps}

def calculate_received_signal(tx_signal, target_location, radar_cfg):
    """Delay the TX signal by the round trip time and add the Doppler shift of the moving target.
    The carrier is RF and never seen in baseband, it only sets the Doppler frequency (positive when the target closes in)."""
    carrier_freq_hz = float(radar_cfg["radar"]["carrier_freq_hz"])
    sampling_period_s = float(radar_cfg["radar"]["Ts_s"])
    radar_location = np.array(radar_cfg["location"]["location_m"])
    line_of_sight = target_location - radar_location
    range_m = np.sqrt(np.sum(line_of_sight ** 2, axis = 1))
    delay_s = 2 * range_m / light_speed
    delayed_signal = add_delay(tx_signal, delay_s / sampling_period_s)
    radial_velocity_mps = np.gradient(range_m, sampling_period_s)
    doppler_freq_hz = -2 * radial_velocity_mps * carrier_freq_hz / light_speed
    doppler_phase = 2 * np.pi * np.cumsum(doppler_freq_hz) * sampling_period_s
    return delayed_signal * np.exp(1j * doppler_phase)
