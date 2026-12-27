"""Estimate how fast the tape drives start and stop, from the motor's data.

Sources and conclusions are in evidence/clock.md. The defaults of
the core are round values near the middle of these ranges.
"""

import math

# СЛ-569К: armature ohms, henries, kg m2 with 10% for the sprocket and disc
R, L, ARMATURE = 40, 0.29, 3.0e-4
CELL = 0.013
PITCH = 4.75e-3  # perforation of 35 mm film
RADIUS = 16 * PITCH / (2 * math.pi)
FILM = 6.5e-3  # kg per metre, estimated
STEP = 2e-5
# Volts per rad/s at 0.8 A for the two ends of the rated speed, 850 to 1050
FULL_FIELD = [(110 - 0.8 * R) / (n * math.pi / 30) for n in (850, 1050)]


def start(volts, k, load, inertia, speed):
    """Time lost against a tape that starts at once, in seconds."""
    i = w = angle = 0
    for _ in range(int(2 / STEP)):
        i += STEP * (volts - R * i - k * w) / L
        w = max(0, w + STEP * (k * i - load) / inertia)
        angle += w * STEP
    return 2 - angle / speed


def coast(k, load, inertia, speed, solenoid):
    """Angle after switching off, with the armature across the solenoid."""
    w, angle = speed, 0
    while w > 0:
        w -= STEP * (load + k * k * w / (R + solenoid)) / inertia
        angle += max(w, 0) * STEP
    return angle


# Armature volts, share of the full field flux, perforations in a word.
# The flux at 65 V is not known: 0.59 is proportional, 0.85 saturated.
for name, volts, fluxes, perforations in (
    ("punched", 110, (0.59, 0.7, 0.85), 4),
    ("magnetic", 65, (1,), 2),
):
    word = perforations / 16 * 2 * math.pi
    speed = word / CELL
    print(f"{name}: {speed * 30 / math.pi:.0f} rpm")
    for metres in (0, 50, 200):
        inertia = ARMATURE + metres * FILM * RADIUS**2
        delays, coasts = [], []
        for k in (full * flux for full in FULL_FIELD for flux in fluxes):
            load = k * (volts - k * speed) / R  # the load that gives 13 ms
            delays.append(start(volts, k, load, inertia, speed))
            for solenoid in (0, 40, 200, 1e9):
                coasts.append(coast(k, load, inertia, speed, solenoid) / word)
        print(
            f"  {metres:3} m of tape: start loses {min(delays) * 1e3:.0f}-"
            f"{max(delays) * 1e3:.0f} ms, stop coasts "
            f"{min(coasts):.1f}-{max(coasts):.1f} words"
        )
