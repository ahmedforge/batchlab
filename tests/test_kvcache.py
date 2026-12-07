import pytest

from batchlab.kvcache import ContiguousCache, PagedCache
from batchlab.models import Request, Server
from batchlab.schedulers.continuous import ContinuousScheduler


def request(i):
    return Request(i, 0, 3, 2)


@pytest.mark.parametrize("factory,size,capacity,waste", [
    (ContiguousCache, 16, 2, 11),
    (PagedCache, 4, 4, 3),
])
def test_capacity_and_reuse(factory, size, capacity, waste):
    cache = factory(32, size)
    for i in range(capacity):
        assert cache.allocate(request(i))
    assert not cache.allocate(request(99))
    assert cache.internal_fragmentation == waste * capacity
    assert cache.peak_concurrent == capacity
    blocks = cache.block_table[0]
    cache.free(0)
    assert cache.allocate(request(99))
    assert cache.block_table[99] == blocks
    for i in list(cache.block_table):
        cache.free(i)
    assert sorted(cache.free_list) == list(range(32 // size))
    assert cache.internal_fragmentation == 0


def test_limited_scheduler_drains_queue():
    cache = PagedCache(8, 4)
    scheduler = ContinuousScheduler(Server(4), cache)
    result = scheduler.run(request(i) for i in range(5))
    assert [c.request.id for c in result.completions] == list(range(5))
    assert cache.peak_concurrent == 1
    assert not cache.block_table


def test_failed_admission_releases_active_request():
    cache = ContiguousCache(16, 8)
    with pytest.raises(ValueError, match="max_seq_len"):
        ContinuousScheduler(Server(2), cache).run([request(0), Request(1, 0, 8, 1)])
    assert sorted(cache.free_list) == [0, 1]
