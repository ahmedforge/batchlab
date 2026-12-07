from math import isfinite
from random import Random
from typing import Literal

from .models import Request

Pattern = Literal["poisson", "bursty"]


def generate_traffic(
    *, seed: int, duration: float, rate: float, pattern: Pattern = "poisson"
) -> list[Request]:
    """Sample requests in [0, duration), with rate in requests per second.

    Bursty traffic alternates two seconds on at twice the nominal rate
    with two seconds off, starting in the on state.
    """
    if not isfinite(duration) or duration < 0:
        raise ValueError("duration must be finite and nonnegative")
    if not isfinite(rate) or not 0 < rate or not isfinite(2 * rate):
        raise ValueError("rate must be positive and within the supported range")
    if pattern not in ("poisson", "bursty"):
        raise ValueError(f"unknown traffic pattern: {pattern}")

    rng = Random(seed)
    requests: list[Request] = []
    window_start = 0.0
    while window_start < duration:
        if pattern == "poisson":
            window_end, active_rate = duration, rate
        else:
            window_end, active_rate = min(window_start + 2, duration), 2 * rate

        arrival = window_start + rng.expovariate(active_rate)
        while arrival < window_end:
            requests.append(
                Request(len(requests), arrival, rng.randint(8, 128), rng.randint(4, 64))
            )
            arrival += rng.expovariate(active_rate)

        if pattern == "poisson":
            break
        window_start += 4

    return requests
