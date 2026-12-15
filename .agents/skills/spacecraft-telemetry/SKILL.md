---
name: spacecraft-telemetry
description: Process, analyse and interpret spacecraft telemetry with evidence-based anomaly detection.
---

# Spacecraft Telemetry

- Understand telemetry channels, timestamps, units and sampling frequencies.
- Preserve original data and metadata.
- Validate missing values, duplicates, gaps and invalid measurements.
- Handle irregular sampling and time alignment carefully.
- Document preprocessing and normalisation.
- Avoid train-test leakage.
- Establish reproducible baseline detectors before complex models.
- Consider statistical, temporal and multivariate anomaly detection.
- Distinguish point anomalies from contextual and collective anomalies.
- Group related alerts into incidents without hiding important events.
- Preserve evidence for every detected anomaly.
- Report channel, timestamp, measured value, expected behaviour and deviation.
- Evaluate point-level and event-level performance separately.
- Report false positives, false negatives and uncertainty.
- Never infer subsystem failure from an anomaly alone.
- Preserve the original telemetry for auditability.
