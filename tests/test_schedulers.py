import pytest

from batchlab.models import Request, Server
from batchlab.schedulers.continuous import ContinuousScheduler
from batchlab.schedulers.dynamic import DynamicScheduler
from batchlab.schedulers.static import StaticScheduler
from batchlab.traffic import generate_traffic


def burst():
    return generate_traffic(seed=42, duration=24, rate=12, pattern="bursty")


@pytest.mark.parametrize("policy", [StaticScheduler, DynamicScheduler, ContinuousScheduler])
def test_every_request_finishes_once(policy):
    trace = burst()
    result = policy(Server(8)).run(trace)
    assert sorted(c.request.id for c in result.completions) == [r.id for r in trace]
    assert result.generated_tokens == sum(r.output_tokens for r in trace)


def test_continuous_improves_bursty_tail_latency():
    server = Server(8)
    trace = burst()
    static = StaticScheduler(server).run(trace).metrics(server)
    continuous = ContinuousScheduler(server).run(trace).metrics(server)
    assert continuous.p99_latency < static.p99_latency


def test_dynamic_timeout_and_static_tail_flush():
    trace = [Request(0, 0, 1, 1), Request(1, 10, 1, 1)]
    server = Server(3, 1, 1)
    assert DynamicScheduler(server, timeout=2).run(trace).completions[0].completion_time == 4
    assert StaticScheduler(server).run(trace).completions[0].completion_time == 13
