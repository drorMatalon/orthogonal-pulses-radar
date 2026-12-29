# Orthogonal pulses radar

A simple pulse radar simulator. It sends pulses, adds echoes from moving targets plus noise, and shows the range-Doppler map.

It has two modes, chosen by `pulse.use_orthogonal_pulses` in the config:

| Flag | What is sent | One map row | Max range | Max velocity |
|------|--------------|-------------|-----------|--------------|
| `true` | two orthogonal pulses, A, B, A, B... | 2 time slots | 30 km | 75 m/s |
| `false` (baseline) | only pulse A, A, A... | 1 time slot | 15 km | 75 m/s |

## Install
```
pip install numpy scipy matplotlib
```

## Run
Run from inside the `radar_sim` folder:
```
cd radar_sim
python main.py                 # runs use case 3 (one target over the max range)
python main.py --use_case 2    # runs test/vec_2_three_targets_in_range.json
```
A window opens with the TX signal, each sent pulse (real and imaginary parts), the fast-slow time map and the range-Doppler map. With orthogonal pulses, the dashed red line is the max unambiguous range of a regular radar. When the ghost removal is on, the map is shown before and after it. A red X marks where each real target is.

The terminal shows the max unambiguous range and velocity, and a table of the targets with whether each one is inside them.

## Use cases
"Max range" is the 15 km limit of the regular radar.

| Index | File in `test/` | Targets | Regular radar | Orthogonal pulses |
|-------|----------|---------|---------------|-------------------|
| 1 | `vec_1_one_target_in_range` | 1 km | correct | correct |
| 2 | `vec_2_three_targets_in_range` | 0.3, 0.8 and 1.5 km | correct | correct |
| 3 | `vec_3_one_target_over_max_range` | 18 km | **wrong: shows 3 km** | correct |
| 4 | `vec_4_two_targets_one_over_max_range` | 5 km (strong) and 18 km (weak) | **wrong: the 18 km target shows at 3 km** | correct (with `hadamard`, only after the ghost removal) |
| 5 | `vec_5_weak_target_hidden_by_ghost` | 4 km (strong) and 18 km (very weak), same velocity | **wrong: the 18 km target shows at 3 km** | **the 18 km target is lost**: it sits inside the ghost of the strong one, and is removed with it |

## Flow
### Orthogonal pulses (`true`)
```
create_pulse_pair              -> pulses A and B, by pulse.type
generate_tx                    -> A, B, A, B... every Tr, plus one silent Tr
calculate_received_signal      -> delay + Doppler for each target
add_noise                      -> noise at the use case SNR
built_fast_slow_time_map       -> one row per pulse, each row = 2 time slots (0 1, 1 2, 2 3...)
built_range_doppler_map        -> map 1: matched filter of the pulse of each row + FFT per column
built_range_doppler_map        -> map 2: same, with the opposite pulse in each row
remove_ghosts                  -> where nearby map 2 peak > nearby map 1 peak, map 1 = noise level
plot_*                         -> figures
```

### Regular radar (`false`)
```
create_pulse_pair              -> only pulse A is kept
generate_tx                    -> A, A, A... every Tr
calculate_received_signal      -> delay + Doppler for each target
add_noise                      -> noise at the use case SNR
built_fast_slow_time_map       -> one row per pulse, each row = 1 time slot
built_range_doppler_map        -> matched filter of pulse A per row + FFT per column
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
| `pulse.use_orthogonal_pulses` | `true`: two alternating pulses, `false`: regular radar with one pulse |
| `pulse.type` | `chirp` (up / down) or `hadamard` (two matrix rows) |
| `pulse.bandwidth_hz` | chirp bandwidth (Hz) |
| `pulse.hadamard_matrix_size` | number of chips in the pulse (power of 2) |
| `pulse.hadamard_row_a`, `pulse.hadamard_row_b` | the two rows to send (first row is 0) |
| `location.location_m` | radar position [x, y, z] (m) |
| `processing.window` | `hann` or `none` |
| `processing.ghost_remove.enabled` | `true` or `false`: remove the ghosts made by leakage between the pulses (only with orthogonal pulses) |
| `processing.ghost_remove.area_range_cells` | how far around an opposite pulse peak to clean, to each side (range cells). Keep it at one pulse length: `Tp_s / Ts_s` |
| `processing.ghost_remove.area_doppler_cells` | the same, in Doppler cells |
| `processing.ghost_remove.min_peak_above_noise_db` | ignore opposite peaks weaker than this above the noise, so plain noise is not compared with noise |
| `plot.max_range_m` | max range shown in the plot (m), never above the max range of the radar |
| `plot.dynamic_range_db` | how many dB below the peak to show |

For Hadamard, each chip must be a whole number of samples: `Tp_s / Ts_s / hadamard_matrix_size`.

### The scenario: `radar_sim/test/vec_<index>_<description>.json`
```json
{
    "snr_db": 10,
    "targets": [
        { "location_m": [600, 800, 0], "velocity_mps": [-9, -12, 0], "amplitude": 1 }
    ]
}
```
- `snr_db`: signal to noise ratio.
- `targets`: list of targets, each with a start position and a velocity [x, y, z]. `amplitude` is the echo strength (optional, default 1).

To add a scenario, copy a use case file, rename it to `vec_6_<description>.json` and run `python main.py --use_case 6`.

## Code map
```
radar_sim/
├── main.py                    runs everything and plots
├── config/                    radar settings
├── test/                      scenarios (targets + SNR)
└── lib/
    ├── pulse_radar.py         the radar: TX, receive, range-Doppler map
    ├── ghost_remove.py        finds and removes the ghosts made by leakage between the pulses
    ├── target_generator.py    moves targets, makes the echoes
    ├── common_functions.py    config loading, window, speed of light
    └── support/               signal helpers (chirp, Hadamard, noise, delay), plots and terminal report
```
