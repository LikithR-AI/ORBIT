"""CLI entry point: python3 -m backend.baselines --seed 42."""

from __future__ import annotations

import argparse
import json
import sys

from backend.api.schemas import to_json_compatible
from backend.baselines.benchmark import run_synthetic_baseline_benchmark


def main() -> int:
    parser = argparse.ArgumentParser(description="Run ORBIT's synthetic-only DEC-M7 baseline benchmark.")
    parser.add_argument("--seed", type=int, default=42, help="Synthetic generator base seed (default: 42).")
    args = parser.parse_args()
    report = run_synthetic_baseline_benchmark(seed=args.seed)
    json.dump(to_json_compatible(report), sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
