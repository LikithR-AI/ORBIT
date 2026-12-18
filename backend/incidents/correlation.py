"""Explainable, non-causal correlation logic for grouped anomaly detections."""

from __future__ import annotations

from backend.detection.models import DetectedAnomaly


def explain_correlation(
    detections: tuple[DetectedAnomaly, ...],
    temporal_gap: int,
) -> tuple[tuple[str, ...], str]:
    """Generate explicit, non-causal correlation reasons for a grouped incident."""
    if not detections:
        return ((), "No contributing detections.")

    if len(detections) == 1:
        d = detections[0]
        reasons = (f"single_detection:channel={d.channel_id}:subsystem={d.subsystem.value}",)
        summary = (
            f"Single anomaly detection on {d.channel_id} ({d.subsystem.value}) "
            f"over [{d.start}, {d.end}]."
        )
        return (reasons, summary)

    reasons_list: list[str] = []
    channels = sorted({d.channel_id for d in detections})
    subsystems = sorted({d.subsystem.value for d in detections})

    # Check temporal overlap vs. proximity
    has_overlap = False
    for i in range(len(detections)):
        for j in range(i + 1, len(detections)):
            a, b = detections[i], detections[j]
            if max(a.start, b.start) <= min(a.end, b.end):
                has_overlap = True
                break
        if has_overlap:
            break

    if has_overlap:
        reasons_list.append("temporal_overlap:intervals_intersect")
    else:
        reasons_list.append(f"temporal_proximity:within_gap_{temporal_gap}")

    if len(channels) == 1:
        reasons_list.append(f"repeated_channel_activity:{channels[0]}")
    else:
        reasons_list.append(f"cross_channel_activity:{','.join(channels)}")

    if len(subsystems) == 1:
        reasons_list.append(f"shared_subsystem:{subsystems[0]}")
    else:
        reasons_list.append(f"cross_subsystem_activity:{','.join(subsystems)}")

    summary = (
        f"Grouped {len(detections)} detections across {len(channels)} channel(s) "
        f"({', '.join(channels)}) and subsystem(s) ({', '.join(subsystems)}) "
        f"due to {'temporal overlap' if has_overlap else f'temporal proximity (gap <= {temporal_gap})'}. "
        "Note: temporal co-occurrence does not establish physical causality."
    )
    return (tuple(reasons_list), summary)
