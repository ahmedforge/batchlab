# batchlab

batchlab is a deterministic discrete-event simulator for one question in LLM serving: how much does a short request wait when it shares a batch with a long one? Replay one seeded request trace under three policies and watch their queues, slot utilization, output throughput, and p99 latency in a terminal.

## Run locally

From the repository root in PowerShell, use Python 3.12:

```powershell
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install rich pytest
.\venv\Scripts\python.exe main.py --seed 42 --duration 24 --rate 12 --pattern bursty --batch-size 8
```

Add `--no-live` to print the final tables. Duration controls the arrival window in simulated seconds. The simulation runs until every request completes.

## Architecture

```text
seed + traffic pattern
         |
         v
 ordered request trace
         |
         +--> static / dynamic / continuous --> per-step state --> metrics --+
         |                                                                    |
         +--> continuous with contiguous / paged KV cache --> allocation data |
                                                                   |          |
                                                                   v          v
                                                              terminal dashboard
```

Static batching waits for a full batch, then drains it. The final partial batch starts once the trace is exhausted. Dynamic batching also starts a partial batch when its oldest request reaches a 100 ms deadline. Continuous batching admits waiting requests into free slots before each decode iteration.

## Benchmark results

Each scheduler cell gives **p99 end-to-end latency in seconds / output tokens per simulated second**. Each trace spans 24 seconds at a nominal 12 requests/s with eight slots. The bursty generator alternates two seconds at 24 requests/s with two seconds off. These runs use the default server timings and unconstrained scheduling.

| Pattern | Seed | Requests | Static | Dynamic | Continuous |
|---|---:|---:|---:|---:|---:|
| poisson | 7 | 280 | 13.75 / 240.3 | 14.19 / 236.9 | 6.35 / 302.2 |
| poisson | 21 | 280 | 15.12 / 236.8 | 14.93 / 237.5 | 6.90 / 304.0 |
| poisson | 42 | 273 | 15.09 / 247.5 | 15.01 / 249.0 | 7.59 / 310.8 |
| bursty | 7 | 307 | 20.16 / 238.0 | 20.28 / 238.7 | 11.40 / 302.7 |
| bursty | 21 | 285 | 18.18 / 235.1 | 17.61 / 237.1 | 9.34 / 303.0 |
| bursty | 42 | 289 | 18.85 / 241.3 | 19.43 / 236.7 | 10.70 / 303.1 |

With bursty traffic at seed 42, filling empty slots between decode iterations cut p99 from 18.85 s to 10.70 s. A timeout alone yielded 19.43 s because dispatched batches still had to drain before admitting waiting requests.

Regenerate the table and run the tests:

```powershell
.\venv\Scripts\python.exe scripts\benchmark.py
.\venv\Scripts\python.exe -m pytest -q
```

## Tradeoffs and limitations

- Prefill takes 1 ms per prompt token and runs serially. A decode step costs 10 ms for any nonempty batch. Adding a request can delay decoding during prefill, but a wider decode batch produces more tokens at the same modeled cost.
- KV-cache capacity is measured in token slots. Both allocators know the final sequence length at admission. Paging rounds that length up to whole blocks, so the simulation measures block rounding and avoids mid-generation allocation failures.
- Each dashboard column advances through its own event boundaries. Use its simulated clock when reading queue depth. Reported p99 covers completed requests, so long requests still in flight only enter that statistic later.

## What I would do next

I would allocate KV blocks as tokens are generated and compare two responses to a full cache: pausing admission and preempting a resident request. Replaying the same traces would show how much each choice changes p99 and completed output tokens/s.
