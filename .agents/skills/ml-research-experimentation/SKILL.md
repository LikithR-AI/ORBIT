---
name: ml-research-experimentation
description: Design reproducible machine learning experiments, anomaly detection systems and rigorous model evaluations for ORBIT.
---

# ML Research and Experimentation

## 1. Research methodology
- Define the research question before selecting an algorithm.
- Establish a simple baseline before complex models.
- Read relevant research papers and dataset documentation.
- Distinguish established methods from experimental proposals.
- Never claim novelty without a literature review.
- Document hypotheses, assumptions and limitations.

## 2. Data preparation
- Inspect dataset structure, labels and provenance.
- Preserve original data and metadata.
- Split data appropriately before fitting transformations.
- Fit scalers, imputers and feature transformations using training data only.
- Prevent temporal leakage and test-set contamination.
- Handle missing values and irregular sampling explicitly.
- Never assume anonymised channels have known physical meanings.

## 3. Model selection
- Begin with interpretable statistical baselines.
- Consider rolling statistics, robust z-scores and Isolation Forest.
- Explore supervised or deep-learning methods only when justified.
- Select algorithms based on data characteristics and research objectives.
- Avoid unnecessary model complexity.
- Document hyperparameters and random seeds.

## 4. Anomaly detection
- Distinguish point, contextual and collective anomalies.
- Evaluate temporal behaviour and channel relationships.
- Preserve anomaly timestamps and supporting evidence.
- Separate detection from incident grouping.
- Do not treat every anomaly as a hardware failure.

## 5. Evaluation
- Use precision, recall and F1 where appropriate.
- Consider false-positive and false-negative rates.
- Evaluate point-level and event-level performance separately.
- Report detection delay and alert fragmentation where relevant.
- Use suitable baselines and ablation studies.
- Never optimise on the test set.
- Report negative and inconclusive results honestly.

## 6. Reproducibility
- Fix random seeds where applicable.
- Record dataset versions, preprocessing and parameters.
- Save experiment configurations and evaluation outputs.
- Ensure results can be independently reproduced.
- Track model versions and dependencies.

## 7. Scientific integrity
- Never fabricate experimental results.
- Never manipulate metrics to make a model appear better.
- Report uncertainty, limitations and threats to validity.
- Distinguish correlation from causation.
- Do not claim operational readiness from a prototype.
- Require human review of engineering conclusions.
