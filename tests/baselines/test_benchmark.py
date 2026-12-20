"""Tests for macro and micro-pooled baseline benchmark aggregation."""

from __future__ import annotations

import unittest

from backend.baselines.benchmark import _summarize


class TestBenchmarkAggregation(unittest.TestCase):
    @staticmethod
    def _record(
        *,
        channel_id: str,
        subsystem: str,
        spacecraft_id: str = "SC-1",
        mode: str = "causal",
        seed: int = 42,
        tp: int,
        fp: int,
        fn: int,
    ) -> dict[str, object]:
        precision = tp / (tp + fp) if tp + fp else "N/A"
        recall = tp / (tp + fn) if tp + fn else "N/A"
        if precision == "N/A" or recall == "N/A":
            f1 = "N/A"
        elif precision == 0 and recall == 0:
            f1 = 0.0
        else:
            f1 = 2 * precision * recall / (precision + recall)
        point_metrics = {
            "tp_ev": tp,
            "fp_ev": fp,
            "fn_ev": fn,
            "precision_ev": precision,
            "recall_ev": recall,
            "f1_ev": f1,
        }
        return {
            "baseline": "B1_global_mad",
            "mode": mode,
            "spacecraft_id": spacecraft_id,
            "channel_id": channel_id,
            "subsystem": subsystem,
            "seed": seed,
            "evaluation": {
                "iou_thresholds": {
                    threshold: point_metrics for threshold in ("0.1", "0.3", "0.5")
                },
                "false_alarms": {"fa_rate": 0.0},
                "delay": {"delays": ()},
            },
            "runtime_seconds": 0.01,
        }

    def test_micro_metrics_pool_counts_not_channel_f1(self) -> None:
        records = [
            self._record(channel_id="LARGE", subsystem="EPS", tp=90, fp=10, fn=0),
            self._record(channel_id="SMALL", subsystem="TCS", tp=0, fp=1, fn=9),
        ]
        summary = _summarize(records, "spacecraft_id")[0]

        macro = summary["precision_recall_f1_by_iou"]["0.1"]
        micro = summary["micro_pooled_precision_recall_f1_by_iou"]["0.1"]
        self.assertAlmostEqual(macro["precision_ev"]["mean"], 0.45)
        self.assertAlmostEqual(macro["recall_ev"]["mean"], 0.5)
        self.assertAlmostEqual(macro["f1_ev"]["mean"], (90 / 95) / 2)
        self.assertEqual(micro["seed_count"], 1)
        self.assertEqual(
            (micro["per_seed"][0]["tp_ev"], micro["per_seed"][0]["fp_ev"], micro["per_seed"][0]["fn_ev"]),
            (90, 11, 9),
        )
        self.assertAlmostEqual(micro["precision_ev"]["mean"], 90 / 101)
        self.assertAlmostEqual(micro["recall_ev"]["mean"], 90 / 99)
        self.assertAlmostEqual(micro["f1_ev"]["mean"], 0.9)
        self.assertNotAlmostEqual(micro["f1_ev"]["mean"], macro["f1_ev"]["mean"])

    def test_groups_do_not_mix_spacecraft_or_modes_and_keep_channel_summaries(self) -> None:
        records = [
            self._record(channel_id="A", subsystem="EPS", spacecraft_id="SC-1", mode="causal", seed=1, tp=1, fp=0, fn=0),
            self._record(channel_id="B", subsystem="EPS", spacecraft_id="SC-1", mode="causal", seed=2, tp=1, fp=0, fn=0),
            self._record(channel_id="A", subsystem="EPS", spacecraft_id="SC-2", mode="causal", seed=1, tp=0, fp=1, fn=1),
            self._record(channel_id="A", subsystem="EPS", spacecraft_id="SC-1", mode="offline", seed=1, tp=1, fp=0, fn=0),
        ]

        overall = _summarize(records, "spacecraft_id")
        self.assertEqual({row["spacecraft_id"] for row in overall}, {"SC-1", "SC-2"})
        self.assertEqual({row["mode"] for row in overall}, {"causal", "offline"})
        sc1_causal = next(row for row in overall if row["spacecraft_id"] == "SC-1" and row["mode"] == "causal")
        self.assertEqual(sc1_causal["channel_count"], 2)
        self.assertEqual(sc1_causal["seeds"], [1, 2])
        pooled = sc1_causal["micro_pooled_precision_recall_f1_by_iou"]["0.1"]
        self.assertEqual(pooled["seed_count"], 2)
        self.assertEqual([row["seed"] for row in pooled["per_seed"]], [1, 2])
        self.assertEqual([row["tp_ev"] for row in pooled["per_seed"]], [1, 1])

        channels = _summarize(records, "channel_id")
        self.assertTrue(all(row["channel_count"] == 1 for row in channels))
        self.assertEqual(len(_summarize(records, "subsystem")), 3)


if __name__ == "__main__":
    unittest.main()
