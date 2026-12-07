from math import inf, isfinite

from .static import StaticScheduler


class DynamicScheduler(StaticScheduler):
    def __init__(self, server, timeout=0.1):
        super().__init__(server)
        if not isfinite(timeout) or timeout < 0:
            raise ValueError("timeout must be finite and nonnegative")
        self.timeout = timeout

    def admission_time(self, waiting, active, exhausted):
        if active:
            return inf
        if len(waiting) >= self.server.max_batch_size:
            return waiting[0].arrival_time
        return waiting[0].arrival_time + self.timeout
