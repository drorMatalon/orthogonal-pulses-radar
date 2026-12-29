# Text report for the terminal: the radar limits and the targets of the use case.

# =========================================
# Imports and defines
# =========================================
title_width = 122

# =========================================
# Classes and functions
# =========================================
def print_title(title):
    """Print a section title between two lines, with an empty line above it."""
    print()
    print("=" * title_width)
    print(f"  {title}")
    print("=" * title_width)

def print_radar_limits(regular_range_m, radar_range_m, max_velocity_mps, use_orthogonal_pulses):
    """Print the max unambiguous velocity and range, and the max range our method gives when it is on."""
    print_title("Radar limits")
    print(f"  Max unambiguous velocity:               +-{max_velocity_mps:.1f} m/s")
    print(f"  Max unambiguous range (regular radar):  {regular_range_m / 1e3:.2f} km")
    if use_orthogonal_pulses:
        print(f"  Max range with our method:              {radar_range_m / 1e3:.2f} km")
    else:
        print("  Max range with our method:              not used (use_orthogonal_pulses is false)")

def print_targets_table(targets, regular_range_m, radar_range_m, max_velocity_mps, use_orthogonal_pulses):
    """Print one line per target: its start location, range and velocity, and whether they are inside the limits.
    The orthogonal pulses column is marked as not used when our method is off."""
    print_title("Targets")
    header = f"  {'#':<3}{'Location [x, y, z] (m)':<26}{'Range (km)':<12}{'Velocity (m/s)':<16}"
    header += f"{'In regular range':<18}{'In orthogonal pulses range':<28}{'In velocity limit'}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for target_index, target in enumerate(targets):
        in_regular_range = "yes" if target["range_m"] < regular_range_m else "NO"
        in_orthogonal_range = "yes" if target["range_m"] < radar_range_m else "NO"
        if not use_orthogonal_pulses:
            in_orthogonal_range = "not used"
        in_velocity = "yes" if abs(target["closing_velocity_mps"]) < max_velocity_mps else "NO"
        line = f"  {target_index + 1:<3}{str(target['location_m']):<26}{target['range_m'] / 1e3:<12.2f}{target['closing_velocity_mps']:<+16.1f}"
        line += f"{in_regular_range:<18}{in_orthogonal_range:<28}{in_velocity}"
        print(line)
    print()
    print("  Velocity is radial, + = closing in")
    print()
