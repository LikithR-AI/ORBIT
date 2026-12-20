"""CLI: python3 -m backend.ml --seed 42 --output artifacts"""

from __future__ import annotations

import argparse
import json
import sys

from backend.ml.experiment import run_full_synthetic_experiment, write_experiment_artifacts


def main() -> int:
    parser = argparse.ArgumentParser(description="Run ORBIT's full synthetic-only ML experiment.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic synthetic seed (default: 42).")
    parser.add_argument("--output", default=None, help="Directory for JSON and Markdown artifacts.")
    args = parser.parse_args()
    report = run_full_synthetic_experiment(seed=args.seed)
    print(f"Experiment: {report['experiment_id']}")
    print(f"Status: {report['status']}")
    print("Primary metric: event-level F1 at IoU 0.1 (synthetic data)")
    print("Algorithm                                      F1 score")
    print("--------------------------------------------------------")
    for row in report["algorithms"]:
        score = row["f1_percent"]
        display_score = "N/A" if score is None else f"{score:.2f}%"
        print(f"{row['algorithm']:<45} {display_score:>8}")
    if args.output:
        json_path, markdown_path = write_experiment_artifacts(report, args.output)
        print(f"JSON report: {json_path}")
        print(f"Markdown report: {markdown_path}")
    else:
        print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
