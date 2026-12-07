from ..kvcache import KVCache
from ..models import Server
from .base import Scheduler


class ContinuousScheduler(Scheduler):
    def __init__(self, server: Server, cache: KVCache | None = None):
        super().__init__(server)
        self.cache = cache
        self._resident = set()

    def reserve(self, request):
        if self.cache is None:
            return True
        if not self.cache.allocate(request):
            return False
        self._resident.add(request.id)
        return True

    def release(self, request):
        if self.cache is not None:
            self.cache.free(request.id)
            self._resident.remove(request.id)

    def steps(self, trace):
        try:
            yield from super().steps(trace)
        finally:
            if self.cache is not None:
                for request_id in self._resident:
                    self.cache.free(request_id)
                self._resident.clear()

    def admission_time(self, waiting, active, exhausted):
        return waiting[0].arrival_time
