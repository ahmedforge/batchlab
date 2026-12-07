from .base import Scheduler


class ContinuousScheduler(Scheduler):
    def admission_time(self, waiting, active, exhausted):
        return waiting[0].arrival_time
