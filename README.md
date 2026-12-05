# Orthogonal pulses radar

A simple pulse radar simulator. It sends pulses, adds echoes from moving targets plus noise, and shows the range-Doppler map.

## Install
```
pip install numpy matplotlib
```

## Run
Run from inside the `radar_sim` folder:
```
cd radar_sim
python main.py                 # runs use case 1
python main.py --use_case 2    # runs use case 2 (test/use_case_2.json)
```
A window opens with 3 plots: the TX signal, the fast-slow time map and the range-Doppler map.

## Flow
```
generate_tx                    -> pulse train (chirp every Tr)
calculate_received_signal      -> delay + Doppler for each target
add_noise                      -> noise at the use case SNR
built_fast_slow_time_map       -> one row per pulse
built_range_doppler_map        -> matched filter + FFT across pulses
plot_*                         -> figures
```

## Configure

### The radar: `radar_sim/config/pulse_radar_cfg.json`
| Field | Meaning |
|-------|---------|
| `radar.carrier_freq_hz` | carrier frequency (Hz) |
| `radar.Tp_s` | pulse length (s) |
| `radar.Tr_s` | time between pulses, PRI (s) |
| `radar.Ts_s` | sample time (s) |
| `radar.n_pulses` | number of pulses |
| `radar.tx_power_w` | transmit power (W) |
| `pulse.bandwidth_hz` | chirp bandwidth (Hz) |
| `location.location_m` | radar position [x, y, z] (m) |
| `processing.window` | `hann` or `none` |
| `plot.max_range_m` | max range shown in the plot (m) |
| `plot.dynamic_range_db` | how many dB below the peak to show |

### The scenario: `radar_sim/test/use_case_<N>.json`
```json
{
    "snr_db": 10,
    "targets": [
        { "location_m": [600, 800, 0], "velocity_mps": [-9, -12, 0] }
    ]
}
```
- `snr_db`: signal to noise ratio.
- `targets`: list of targets, each with a start position and a velocity [x, y, z].

To add a scenario, copy a use case file, rename it to `use_case_3.json` and run `python main.py --use_case 3`.

## Code map
```
radar_sim/
├── main.py                    runs everything and plots
├── config/                    radar settings
├── test/                      scenarios (targets + SNR)
└── lib/
    ├── pulse_radar.py         the radar: TX, receive, range-Doppler map
    ├── target_generator.py    moves targets, makes the echoes
    ├── common_functions.py    config loading, window, speed of light
    └── support/               signal helpers (chirp, noise, delay) and plots
```
