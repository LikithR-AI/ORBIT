# ORBIT — Research Plan

Status: Pending research design.

*Note: All research questions, methodologies, and baseline candidates below are **proposed** for the initial NASA-based telemetry prototype. No final dataset has been selected, and no experimental results exist yet.*

## Research Motivation

Spacecraft telemetry monitoring involves high-dimensional, multi-channel time series operating across changing mission modes, thermal cycles, and power states. Traditional operational monitoring relies heavily on static threshold limits and isolated channel alerts, which suffer from two key limitations:
- **Context Blindness:** Static thresholds often miss subtle, multivariate, or temporally evolving anomalies that remain within nominal single-channel bounds.
- **Alert Fatigue & Lack of Explainability:** Isolated point-level alerts without cross-channel correlation or supporting evidence increase false-positive burden on flight engineers and obscure root-cause investigation.

ORBIT is motivated by the need for contextual, explainable, and reproducible anomaly analysis that links every finding to traceable telemetry evidence and explicit uncertainty.

## Research Questions

- **RQ-1 (Anomaly Detection):** How do interpretable statistical baselines compare against classical and time-series machine learning methods on validated NASA spacecraft telemetry in terms of event-level detection performance and false-positive rate?
- **RQ-2 (Temporal & Contextual Analysis):** Does incorporating temporal windowing and multi-channel context improve anomaly detection precision and reduce false positives compared to isolated point-level detection?
- **RQ-3 (Incident Grouping & Correlation):** Can temporal proximity and cross-channel correlation reliably group related channel anomalies into coherent candidate incidents for engineering review?
- **RQ-4 (False-Positive Reduction):** To what extent do mode-aware or contextual filtering strategies reduce false-positive alerts without unacceptably increasing detection delay?
- **RQ-5 (Explainability & Evidence Interpretation):** Can feature attribution and deviation summaries provide traceable, human-interpretable evidence that distinguishes abnormal telemetry behaviour from confirmed failures?

## Existing Approaches

- **Statistical Threshold Methods:** Static limits, rolling z-scores, and moving-average/EWMA control charts; simple and interpretable, but sensitive to non-stationary mission modes.
- **Rule-Based Detection:** Domain-encoded operational rules and state-dependent checks; transparent, but labor-intensive to maintain across subsystems.
- **Classical Machine Learning:** Tree-based or density-based methods (e.g., Isolation Forest, One-Class SVM) applied to engineered window features; effective on tabularized features, though sensitive to feature design.
- **Time-Series Anomaly Detection:** Forecasting-based (e.g., ARIMA, sequence models) and reconstruction-based methods; capture temporal dependencies, but require careful validation against overfitting and mode shifts.
- **Unsupervised & Semi-Supervised Approaches:** Training on nominal-only or mostly-nominal telemetry when anomaly labels are scarce; requires strict separation of unlabeled intervals from verified normal baselines.

## Proposed Methodology

ORBIT will follow a **baseline-first, hypothesis-driven** research methodology:
1. **Dataset Validation:** Complete formal validation and selection of the initial NASA telemetry dataset (per `docs/DATA_STRATEGY.md`) before finalizing model architectures.
2. **Baseline Establishment:** Implement and evaluate simple statistical and rule-based baselines first to establish transparent reference performance.
3. **Iterative Progression:** Introduce classical ML and temporal/contextual methods only if they demonstrate measurable, reproducible improvements over baselines.
4. **Comparative & Grouped Analysis:** Compare isolated channel-level detection against contextual, multi-channel, and incident-grouped analysis.
5. **Evidence & Uncertainty Reporting:** Require every evaluated method to output interpretable supporting evidence and uncertainty indicators.

## Baseline Models

The following baseline candidates are proposed for initial benchmarking (no superiority is assumed prior to testing):
- **Static & Rolling Statistical Thresholds (Z-score / IQR):** Essential reference point for interpretability, speed, and operational familiarity.
- **Rule-Based / Rate-of-Change Checks:** Captures domain-intuitive step changes and out-of-range artifacts.
- **Isolation Forest:** Representative unsupervised tabular baseline on windowed telemetry features, suitable when labeled anomalies are scarce.
- **Simple Forecasting Residual Baseline (e.g., Rolling Mean / Persistence / Linear Autoregression):** Evaluates whether temporal prediction residuals add value over static thresholds.

## Experimental Design

- **Temporal Splits:** Use strict chronological train/validation/test splits to reflect operational deployment and prevent future-to-past data leakage.
- **Leakage Prevention:** Fit all scalers, thresholds, and feature extractors exclusively on training data; exclude anomaly labels from feature construction.
- **Class Imbalance & Limited Labels:** Evaluate using imbalance-aware metrics and semi-supervised/unsupervised training protocols where labeled anomalies are reserved for validation and testing.
- **Ablation Studies:** Systematically test the impact of window size, feature sets, and cross-channel grouping versus isolated channel detection.

## Evaluation Metrics

Metrics will be reported at both **point-level** and **event-level** (interval-based), noting their respective limitations:
- **Precision, Recall, and F1-Score:** Measure detection accuracy under class imbalance; point-level F1 can over-weight long anomaly intervals, so event-level F1 will be prioritized.
- **False-Positive Rate (FPR) / Alerts per Unit Time:** Critical for assessing operational alert fatigue.
- **Detection Delay:** Time elapsed between true anomaly onset and first detection (where onset timestamps are reliably annotated).
- **PR-AUC (Precision-Recall Area Under Curve):** Preferred over ROC-AUC for heavily imbalanced telemetry datasets.

## Reproducibility

All experiments will enforce end-to-end reproducibility:
- **Dataset Versioning & Provenance:** Cryptographic checksums (SHA-256), source URLs, and immutable raw data.
- **Configuration & Seed Tracking:** Versioned experiment configs (YAML/JSON) and fixed random seeds for all stochastic methods.
- **Model & Experiment Versioning:** Track git commit hashes, parameter sets, and split boundaries for every run.
- **Environment Tracking:** Pin Python and library versions in lockfiles/containers.

## Limitations

- **Dataset-Specific Behaviour:** Findings on a single NASA dataset may reflect mission-specific operational modes and sensor characteristics.
- **Label Quality:** Incomplete or noisy anomaly annotations can affect both supervised evaluation and false-positive accounting.
- **Generalization:** Prototype results cannot be assumed to generalize to other spacecraft without independent validation.
- **Computational Constraints:** Local workstation resources limit large-scale hyperparameter sweeps or heavy deep-learning architectures in the initial phase.
- **Interpretation Uncertainty:** Statistical anomalies indicate abnormal telemetry behaviour, not confirmed hardware or software failures.

## Expected Contributions

- **Engineering Contributions:** A modular, reproducible, open-research telemetry analysis prototype with provenance tracking, baseline benchmarks, and evidence-linked reporting.
- **Potential Research Contributions (Pending Validation):** Empirical comparison of baseline versus contextual/grouped anomaly detection on validated NASA telemetry, and structured evaluation of explainable evidence generation for spacecraft incident review. No novelty claims are made prior to literature review and experimental validation.
