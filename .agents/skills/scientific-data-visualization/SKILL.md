---
name: scientific-data-visualization
description: Create accurate, interactive and publication-quality scientific visualisations, spacecraft telemetry plots and aerospace monitoring dashboards.
---

# Scientific Data Visualisation

## Objective
Present scientific and engineering data accurately, clearly and interactively.

## 1. Data integrity
- Visualise actual data, not invented measurements.
- Preserve original units, timestamps and sampling intervals.
- Identify missing values, gaps and invalid measurements.
- Never silently interpolate or discard important observations.
- Clearly label simulated, sample and real mission data.

## 2. Telemetry visualisation
- Build time-series charts for individual telemetry channels.
- Show normal operating ranges and configured thresholds.
- Highlight detected anomalies and incident intervals.
- Support channel selection and time-range filtering.
- Display units, timestamps and measurement values.
- Allow comparison of multiple related channels.
- Distinguish raw measurements from processed values.

## 3. Scientific chart design
- Select chart types appropriate to the data.
- Use readable axes, legends, labels and units.
- Avoid misleading scales and truncated axes.
- Use consistent scientific notation where appropriate.
- Display uncertainty and reference ranges when available.
- Avoid decorative effects that obscure data.

## 4. Interactive dashboards
- Support zooming, panning and tooltips.
- Provide useful filters and selectable telemetry channels.
- Connect charts to incident and subsystem information.
- Support coordinated views across related charts.
- Make important information accessible without excessive navigation.

## 5. Aerospace health monitoring
- Display subsystem health indicators with clear definitions.
- Show anomaly counts and incident history.
- Present severity with consistent, meaningful visual encoding.
- Distinguish detected anomalies from confirmed failures.
- Provide evidence and timestamps for every alert.
- Never imply that a visual indicator proves spacecraft failure.

## 6. Technical implementation
- Follow the approved frontend architecture.
- Use the project's selected charting library.
- Keep chart components reusable.
- Optimise rendering for large time-series datasets.
- Avoid unnecessary re-rendering and data duplication.
- Validate chart behaviour with representative test data.

## 7. Quality assurance
- Verify plotted values against source data.
- Check time zones, units and axis scales.
- Test missing data and irregular sampling.
- Ensure accessible colours and readable typography.
- Compare visual output with scientific requirements.
