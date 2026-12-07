import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from batchlab.dashboard import display
from batchlab.models import Server
from batchlab.traffic import generate_traffic


def main():
    parser = argparse.ArgumentParser(description="Compare LLM inference schedulers.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--duration", type=float, default=24, help="arrival window in seconds")
    parser.add_argument("--rate", type=float, default=12, help="mean arrivals per second")
    parser.add_argument("--pattern", choices=("poisson", "bursty"), default="poisson")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--no-live", action="store_true", help="print final results only")
    args = parser.parse_args()
    try:
        server = Server(args.batch_size)
        trace = generate_traffic(seed=args.seed, duration=args.duration,
                                 rate=args.rate, pattern=args.pattern)
    except ValueError as error:
        parser.error(str(error))
    display(trace, server, live=not args.no_live)


if __name__ == "__main__":
    main()
