from math import inf

from .base import Scheduler


class StaticScheduler(Scheduler):
    def admission_time(self, waiting, active, exhausted):
        if not active and (len(waiting) >= self.server.max_batch_size or exhausted):
            return waiting[0].arrival_time
        return inf
