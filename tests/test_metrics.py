import pytest

from batchlab.metrics import Metrics, percentile, summarize
from batchlab.models import Completion, Request


@pytest.mark.parametrize(
    ("values", "percent", "expected"),
    [
        ([40, 10, 30, 20], 0, 10),
        ([40, 10, 30, 20], 50, 25),
        ([40, 10, 30, 20], 95, 38.5),
        ([40, 10, 30, 20], 99, 39.7),
        ([40, 10, 30, 20], 100, 40),
        ([5], 99, 5),
        ([], 50, 0),
    ],
)
def test_percentile(values, percent, expected):
    assert percentile(values, percent) == pytest.approx(expected)


def test_summary_includes_inflight_tokens_and_slot_time():
    completion = Completion(Request(0, 1, 8, 4), 2, 3)

    assert summarize(
        [completion],
        elapsed_seconds=4,
        generated_tokens=6,
        occupied_slot_seconds=4,
        max_batch_size=2,
    ) == Metrics(1.5, 1, 2, 2, 2, 0.5)


def test_empty_summary():
    assert summarize(
        [], elapsed_seconds=0, generated_tokens=0, occupied_slot_seconds=0, max_batch_size=2
    ) == Metrics(0, 0, 0, 0, 0, 0)
