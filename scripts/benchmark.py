"""Print the README results table as Markdown."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from batchlab.models import Server
from batchlab.schedulers.continuous import ContinuousScheduler
from batchlab.schedulers.dynamic import DynamicScheduler
from batchlab.schedulers.static import StaticScheduler
from batchlab.traffic import generate_traffic


def main():
    server = Server(8)
    print("| Pattern | Seed | Requests | Static | Dynamic | Continuous |")
    print("|---|---:|---:|---:|---:|---:|")
    for pattern in ("poisson", "bursty"):
        for seed in (7, 21, 42):
            trace = generate_traffic(seed=seed, duration=24, rate=12, pattern=pattern)
            cells = [pattern, str(seed), str(len(trace))]
            for policy in (StaticScheduler, DynamicScheduler, ContinuousScheduler):
                metrics = policy(server).run(trace).metrics(server)
                cells.append(f"{metrics.p99_latency:.2f} / {metrics.tokens_per_second:.1f}")
            print("| " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
