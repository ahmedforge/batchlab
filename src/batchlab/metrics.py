from collections.abc import Iterable
from dataclasses import dataclass
from math import ceil, floor
from statistics import fmean

from .models import Completion


def percentile(values: Iterable[float], percent: float) -> float:
    """Return the linearly interpolated percentile, or zero for no samples."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return _percentile(sorted(values), percent)


def _percentile(samples: list[float], percent: float) -> float:
    if not samples:
        return 0.0
    rank = (len(samples) - 1) * (percent / 100)
    lower, upper = floor(rank), ceil(rank)
    return samples[lower] + (samples[upper] - samples[lower]) * (rank - lower)


@dataclass(frozen=True, slots=True)
class Metrics:
    tokens_per_second: float
    mean_ttft: float
    p50_latency: float
    p95_latency: float
    p99_latency: float
    slot_utilization: float


def summarize(
    completions: Iterable[Completion],
    *,
    elapsed_seconds: float,
    generated_tokens: int,
    occupied_slot_seconds: float,
    max_batch_size: int,
) -> Metrics:
    """Summarize a window from time zero through elapsed_seconds.

    Include tokens and slot time from in-flight requests in the counters.
    Latency and TTFT summarize requests that finished within the window.
    """
    latencies: list[float] = []
    ttfts: list[float] = []
    for completion in completions:
        latencies.append(completion.latency)
        ttfts.append(completion.ttft)
    latencies.sort()

    return Metrics(
        tokens_per_second=generated_tokens / elapsed_seconds if elapsed_seconds else 0.0,
        mean_ttft=fmean(ttfts) if ttfts else 0.0,
        p50_latency=_percentile(latencies, 50),
        p95_latency=_percentile(latencies, 95),
        p99_latency=_percentile(latencies, 99),
        slot_utilization=(
            occupied_slot_seconds / (elapsed_seconds * max_batch_size)
            if elapsed_seconds
            else 0.0
        ),
    )
