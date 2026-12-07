from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from math import inf

from ..metrics import Metrics, summarize
from ..models import Completion, Request, Server


@dataclass
class State:
    time: float = 0.0
    queue_depth: int = 0
    generated_tokens: int = 0
    occupied_slot_seconds: float = 0.0
    completions: list[Completion] = field(default_factory=list)

    def metrics(self, server: Server) -> Metrics:
        return summarize(self.completions, elapsed_seconds=self.time,
                         generated_tokens=self.generated_tokens,
                         occupied_slot_seconds=self.occupied_slot_seconds,
                         max_batch_size=server.max_batch_size)


@dataclass
class Slot:
    request: Request
    produced: int = 0
    first_token: float = 0.0


class Scheduler(ABC):
    def __init__(self, server: Server):
        self.server = server

    @abstractmethod
    def admission_time(self, waiting: deque[Request], active: int, exhausted: bool) -> float:
        """Earliest dispatch time, or infinity to wait for another event."""

    def reserve(self, request: Request) -> bool:
        return True

    def release(self, request: Request) -> None:
        pass

    def steps(self, trace: Iterable[Request]) -> Iterator[State]:
        """Yield the current mutable state at idle arrivals and decode boundaries."""
        pending = deque(sorted(trace, key=lambda r: r.arrival_time))
        waiting: deque[Request] = deque()
        slots: list[Slot] = []
        state = State()

        def collect_arrivals():
            while pending and pending[0].arrival_time <= state.time:
                waiting.append(pending.popleft())
            state.queue_depth = len(waiting)

        while pending or waiting or slots:
            collect_arrivals()
            deadline = self.admission_time(waiting, len(slots), not pending) if waiting else inf
            if deadline <= state.time:
                for _ in range(min(len(waiting), self.server.max_batch_size - len(slots))):
                    if not self.reserve(waiting[0]):
                        if not slots:
                            raise ValueError("insufficient available cache for queued request")
                        break
                    request = waiting.popleft()
                    slots.append(Slot(request))
                    cost = self.server.prefill_time(request)
                    state.time += cost
                    state.occupied_slot_seconds += cost * len(slots)
            if slots:
                state.time += self.server.decode_step_seconds
                state.occupied_slot_seconds += self.server.decode_step_seconds * len(slots)
                state.generated_tokens += len(slots)
                survivors = []
                for slot in slots:
                    slot.produced += 1
                    if slot.produced == 1:
                        slot.first_token = state.time
                    if slot.produced == slot.request.output_tokens:
                        self.release(slot.request)
                        state.completions.append(Completion(slot.request, slot.first_token, state.time))
                    else:
                        survivors.append(slot)
                slots = survivors
            else:
                state.time = min(deadline, pending[0].arrival_time if pending else inf)
            collect_arrivals()
            yield state

    def run(self, trace: Iterable[Request]) -> State:
        state = State()
        for state in self.steps(trace):
            pass
        return state
