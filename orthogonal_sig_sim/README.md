# Orthogonality check of pulse pairs

## Goal
Check how orthogonal two pulses stay when the echo has a **delay** (time) and a **Doppler shift** (frequency), for use in a pulse radar.

This is a POC: only 2 pulses from each family.

## The two families
| Family | Pulse A | Pulse B |
|--------|---------|---------|
| LFM chirp | rising frequency | falling frequency |
| Hadamard | one matrix row | another matrix row |

Hadamard rows are +1 / -1 codes. Each value is one chip of the baseband pulse, as a phase of 0 or pi: `exp(j * phase)`.

## What we calculate
The ambiguity: how much of pulse A comes out of the matched filter of pulse B, for every delay and Doppler.

`|X(delay, doppler)| = | sum over t of A(t) * conj(B(t - delay)) * exp(j * 2 * pi * doppler * t) |`

It is normalized by the pulse energy: 1 = looks like the same pulse, 0 = fully orthogonal.

## What we plot
One figure with 4 3D subplots: delay on x, Doppler on y, ambiguity power on z, in dB (0 dB = same pulse). Values below -40 dB are drawn at -40 dB.

| | Baseline (A vs itself) | Orthogonal case (A vs B) |
|---|---|---|
| **Chirp** | up vs up | up vs down |
| **Hadamard** | row a vs row a | row a vs row b |

- **Baseline:** we want one sharp peak at zero delay and zero Doppler. The chirp gives a tilted ridge instead, because a Doppler shift looks like a small delay.
- **Orthogonal case:** we want it low everywhere.

## Run
```
pip install numpy scipy matplotlib
python orthogonal_sig_sim.py
```
It opens the figure and prints the highest value of each plot.

## Configure: `config/parameters.json`
| Field | Meaning |
|-------|---------|
| `pulse.pulse_width_s` | pulse length, same for both families (s) |
| `pulse.Ts_s` | sample time (s) |
| `chirp.bandwidth_hz` | chirp bandwidth (Hz) |
| `hadamard.matrix_size` | matrix size = number of chips in the pulse (power of 2) |
| `hadamard.row_a`, `hadamard.row_b` | the two rows to compare (first row is 0) |
| `doppler.max_doppler_hz` | Doppler axis goes from minus to plus this value (Hz) |
| `doppler.n_doppler_bins` | number of Doppler points. Keep it odd so zero Doppler is included; more points make the 3D view slower to rotate |

- Each chip must be a whole number of samples: `pulse_width_s / Ts_s / matrix_size`.
- The Hadamard bandwidth is about `matrix_size / pulse_width_s`. For a fair comparison, keep it equal to the chirp bandwidth (the default is 5 MHz for both).

## Flow
```
load_config                                     -> parameters
        |
validate_config                                 -> stop on values that do not fit
        |
create_chirp_pair      create_hadamard_pair     -> pulses A and B
        |                       |
calculate_ambiguity    (A vs A, A vs B)         -> |X(delay, doppler)|
        |                       |
plot_ambiguity         (one subplot each)       -> 2 x 2 figure
```
