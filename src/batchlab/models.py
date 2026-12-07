from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Request:
    id: int
    arrival_time: float
    prompt_tokens: int
    output_tokens: int


@dataclass(frozen=True, slots=True)
class Server:
    """GPU capacity and timing in simulated seconds."""

    max_batch_size: int
    prefill_seconds_per_token: float = 0.001
    decode_step_seconds: float = 0.01

    def __post_init__(self) -> None:
        if min(self.max_batch_size, self.prefill_seconds_per_token, self.decode_step_seconds) <= 0:
            raise ValueError("server capacity and step times must be positive")

    def prefill_time(self, request: Request) -> float:
        return request.prompt_tokens * self.prefill_seconds_per_token


@dataclass(frozen=True, slots=True)
class Completion:
    request: Request
    first_token_time: float
    completion_time: float

    @property
    def ttft(self) -> float:
        return self.first_token_time - self.request.arrival_time

    @property
    def latency(self) -> float:
        return self.completion_time - self.request.arrival_time
