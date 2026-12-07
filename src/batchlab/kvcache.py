"""KV-cache capacity in token slots. Reserve the known sequence length at admission."""

from abc import ABC, abstractmethod
from heapq import heappop, heappush

from .models import Request


class KVCache(ABC):
    def __init__(self, budget: int, unit_size: int):
        if budget < 1 or unit_size < 1:
            raise ValueError("budget and allocation size must be positive")
        self.budget = budget
        self.unit_size = unit_size
        self.free_list = list(range(budget // unit_size))
        self.block_table: dict[int, tuple[int, ...]] = {}
        self._lengths: dict[int, int] = {}
        self.peak_concurrent = 0

    @abstractmethod
    def units_needed(self, length: int) -> int:
        """Return allocation units required for a complete sequence."""

    @property
    def internal_fragmentation(self) -> int:
        """Reserved token slots beyond the final lengths of resident sequences."""
        allocated = self.budget // self.unit_size - len(self.free_list)
        return allocated * self.unit_size - sum(self._lengths.values())

    def allocate(self, request: Request) -> bool:
        if request.id in self.block_table:
            raise ValueError("request already allocated")
        length = request.prompt_tokens + request.output_tokens
        if length < 1:
            raise ValueError("sequence length must be positive")
        count = self.units_needed(length)
        if count > self.budget // self.unit_size:
            raise ValueError("request exceeds cache capacity")
        if count > len(self.free_list):
            return False
        self.block_table[request.id] = tuple(heappop(self.free_list) for _ in range(count))
        self._lengths[request.id] = length
        self.peak_concurrent = max(self.peak_concurrent, len(self.block_table))
        return True

    def free(self, request_id: int) -> None:
        for block in self.block_table.pop(request_id):
            heappush(self.free_list, block)
        del self._lengths[request_id]


class ContiguousCache(KVCache):
    def __init__(self, budget: int, max_seq_len: int):
        super().__init__(budget, max_seq_len)

    def units_needed(self, length: int) -> int:
        if length > self.unit_size:
            raise ValueError("sequence exceeds max_seq_len")
        return 1


class PagedCache(KVCache):
    def __init__(self, budget: int, block_size: int):
        super().__init__(budget, block_size)

    def units_needed(self, length: int) -> int:
        return (length + self.unit_size - 1) // self.unit_size
