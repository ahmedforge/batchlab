from contextlib import ExitStack, closing
from time import sleep

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table

from .kvcache import ContiguousCache, PagedCache
from .models import Request, Server
from .schedulers.base import State
from .schedulers.continuous import ContinuousScheduler
from .schedulers.dynamic import DynamicScheduler
from .schedulers.static import StaticScheduler


def comparison(states, server):
    table = Table(title="Inference scheduling", header_style="bold cyan")
    table.add_column("Metric")
    for name in states:
        table.add_column(name, justify="right")
    metrics = [state.metrics(server) for state in states.values()]
    table.add_row("Simulated s", *(f"{s.time:.2f}" for s in states.values()))
    table.add_row("Queue depth", *(str(s.queue_depth) for s in states.values()))
    bars = []
    for metric in metrics:
        count = round(metric.slot_utilization * 8)
        bars.append(f"{'#' * count}{'-' * (8 - count)} {metric.slot_utilization:.0%}")
    table.add_row("Slot utilization", *bars)
    table.add_row("Output tokens/s", *(f"{m.tokens_per_second:.1f}" for m in metrics))
    table.add_row("P99 latency (s)", *(
        f"{m.p99_latency:.3f}" if s.completions else "n/a"
        for s, m in zip(states.values(), metrics)
    ))
    return table


def display(trace: list[Request], server: Server, live: bool) -> None:
    console = Console()
    policies = {
        "Static": StaticScheduler(server),
        "Dynamic": DynamicScheduler(server),
        "Continuous": ContinuousScheduler(server),
    }
    states = {name: State() for name in policies}
    # Two additional continuous runs isolate the memory policy comparison.
    max_length = max((r.prompt_tokens + r.output_tokens for r in trace), default=1)
    block_size = 16
    budget = max(block_size * ((max_length + block_size - 1) // block_size),
                 max_length * max(1, server.max_batch_size // 2))
    caches = {"Contiguous": ContiguousCache(budget, max_length),
              "Paged": PagedCache(budget, block_size)}
    peaks = dict.fromkeys(caches, 0)
    for name, cache in caches.items():
        policies[name] = ContinuousScheduler(server, cache)

    def render():
        table = Table()
        for label in ("Allocator", "Resident", "Peak resident", "Peak step-end waste (slots)"):
            table.add_column(label)
        for name, cache in caches.items():
            table.add_row(name, str(len(cache.block_table)), str(cache.peak_concurrent),
                          str(peaks[name]))
        return Group(comparison(states, server),
                     Panel(table, title=f"Continuous batching KV-cache | {budget} token slots"))

    with ExitStack() as stack:
        streams = {name: stack.enter_context(closing(policy.steps(trace)))
                   for name, policy in policies.items()}
        screen = stack.enter_context(Live(render(), console=console, auto_refresh=False)) if live else None
        iteration = 0
        while streams:
            for name, stream in list(streams.items()):
                state = next(stream, None)
                if state is None:
                    del streams[name]
                elif name in states:
                    states[name] = state
                else:
                    peaks[name] = max(peaks[name], caches[name].internal_fragmentation)
            iteration += 1
            if screen and iteration % 10 == 0:
                screen.update(render(), refresh=True)
                sleep(0.04)
        if screen:
            screen.update(render(), refresh=True)
        else:
            console.print(render())
