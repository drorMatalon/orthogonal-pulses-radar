# Work plan: using different pulses to fix range confusion

## What this work is about
- **What we make:** a radar simulator in Python, and a paper in `.tex`.
- **The problem:** if the radar sends pulses very often, it measures speed well. But an echo from a far target can come back after the next pulse was already sent. Then the radar thinks it belongs to the new pulse and puts the target too close.
- **If we send pulses less often:** the range is fine, but fast targets are measured at the wrong speed. So we are stuck choosing between good range and good speed.
- **The idea:** don't send the same pulse every time. Switch between different pulses that don't look alike (A, B, A, B…). Now when an echo comes back, the radar can tell which pulse it came from.
- **What we gain:** we send pulses often (good speed) and still get the right range for far targets.
- **The catch:** the pulses are never 100% different. A small part of a strong close echo leaks into the other pulse's result and can hide a weak far target.
## Stages
| # | Stage | What we write / do |
|---|-------|--------------------|
| 1 | Introduction | Why sending pulses often is good for speed but bad for range, and how different pulses solve it |
| 2 | Signal model | The math: what we send, what comes back (delayed and with Doppler shift), and how we match each echo to its pulse |
| 3 | Processing | Range: check each echo against the current pulse and the previous ones, to find which pulse it came from. Speed: show it still works even though the pulses are different |
| 4 | Simulation and results | Same pulse vs different pulses: a far target shows up too close vs in the right place, a fast target is measured correctly, and the leakage is shown |

## Alternative topic (not part of this work): MIMO radar
- A different homework option, kept here in case we switch to it.
- Several antennas each send their own pulse at the same time.
- The receiver separates them, which acts like a much bigger antenna and gives sharper direction finding.
- The catch: the pulses are never fully separated, so some signal leaks between the antennas.
