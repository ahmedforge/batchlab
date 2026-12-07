import pytest

from batchlab.traffic import generate_traffic


@pytest.mark.parametrize("pattern", ["poisson", "bursty"])
def test_traffic_is_seeded_and_ordered(pattern):
    options = dict(duration=12, rate=8, pattern=pattern)
    trace = generate_traffic(seed=11, **options)

    assert trace == generate_traffic(seed=11, **options)
    assert trace != generate_traffic(seed=12, **options)
    assert [request.id for request in trace] == list(range(len(trace)))
    arrivals = [request.arrival_time for request in trace]
    assert arrivals == sorted(arrivals)
    assert all(0 <= arrival < 12 for arrival in arrivals)
    assert all(request.prompt_tokens > 0 and request.output_tokens > 0 for request in trace)


def test_bursty_traffic_respects_off_windows():
    trace = generate_traffic(seed=11, duration=12, rate=8, pattern="bursty")

    assert {int(request.arrival_time // 4) for request in trace} == {0, 1, 2}
    assert all(request.arrival_time % 4 < 2 for request in trace)
