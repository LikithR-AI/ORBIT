# ORBIT — Research Plan

Status: Synthetic-Data MVP authorized (`ADR-0005`); empirical NASA validation deferred (`DEC-M1`–`DEC-M7` preserved).

*Note: All research questions, methodologies, and baseline candidates below are **proposed** for the initial NASA-based telemetry prototype. No final dataset has been selected, and no experimental results exist yet.*

## Research Motivation

Spacecraft telemetry monitoring involves high-dimensional, multi-channel time series operating across changing mission modes, thermal cycles, and power states. Traditional operational monitoring relies heavily on static threshold limits and isolated channel alerts, which suffer from two key limitations:
- **Context Blindness:** Static thresholds often miss subtle, multivariate, or temporally evolving anomalies that remain within nominal single-channel bounds.
- **Alert Fatigue & Lack of Explainability:** Isolated point-level alerts without cross-channel correlation or supporting evidence increase false-positive burden on flight engineers and obscure root-cause investigation.

ORBIT is motivated by the need for contextual, explainable, and reproducible anomaly analysis that links every finding to traceable telemetry evidence and explicit uncertainty.

## Research Questions

- **RQ-1 (Anomaly Detection):** How do interpretable statistical baselines compare against classical and time-series machine learning methods on validated NASA spacecraft telemetry in terms of event-level detection performance and false-positive rate?
- **RQ-2 (Temporal & Contextual Analysis):** Does incorporating temporal windowing and multi-channel context improve anomaly detection precision and reduce false positives compared to isolated point-level detection?
- **RQ-3 (Incident Grouping & Correlation):** Can temporal proximity and cross-channel correlation reliably group related channel anomalies into coherent candidate incidents for engineering review? *(Per `DEC-M1`, on SMAP/MSL—where channels are independent files without shared clock metadata, pending Phase 1 verification—`RQ-3` is scoped to within-channel temporal grouping and command-conditioned detection (`Ridge-ARX`); cross-channel correlation is deferred until a time-synchronized multivariate dataset is validated.)*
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

The following baseline suite (`DEC-M7`) is proposed for initial benchmarking (no superiority is assumed prior to testing; `B0a` uses $R = 30$ fixed seeds and `B6` uses $R = 10$ fixed seeds):
- **Sanity Lower Bounds (`B0a`, `B0b`):** `B0a` Uniform Random ($\mathcal{U}(0, 1)$, $R = 30$ seeds, reporting `mean ± SD` and `median [IQR]`) and `B0b` Constant Positive ($s_t \equiv 1$).
- **Distribution & Step Baselines (`B1`–`B3`):** `B1` Global MAD, `B2` Causal Rolling MAD, and `B3` Persistence / Diff-1.
- **Forecasting Baselines (`B4` `Ridge-AR`, `B5` `Ridge-ARX`):** Consume strictly lagged inputs $[t-p, \dots, t-1]$ (plus strictly lagged commands $\ell \ge 1$ for `Ridge-ARX`, per `DEC-M6`) to forecast $\tilde{x}_t$ and score prediction residual $|\tilde{x}_t - \hat{x}_t|$.
- **Windowed Isolation Forest (`B6` `IF-Window`, $R = 10$ seeds):** Embeds the causal trailing vector $\mathbf{z}_t = [\tilde{x}_{t-W_{\text{if}}+1}, \dots, \tilde{x}_t]^\top \in \mathbb{R}^{W_{\text{if}}}$ (no points $> t$) and scores unsupervised path-length isolation density relative to training windows.

## Experimental Design

- **Temporal Splits & Purge Gap (`DEC-M3`):** Let $N_{\text{tr}}$ be the channel `train` length. Reserve a purge gap $N_{\text{purge}} = \Delta_{\text{purge}} \ge \max(p_{\max}, W_{\max})$ between the fitting and calibration segments, leaving $N_{\text{eff}} = N_{\text{tr}} - N_{\text{purge}}$ effective samples ($N_{\text{eff}} \ge 2$ is only a mathematical non-empty-split condition, not evidence of adequate fitting or calibration). Apply the 80/20 ratio to $N_{\text{eff}}$: $N_{\text{fit}} = \lfloor 0.8 \cdot N_{\text{eff}} \rfloor$ and $N_{\text{cal}} = N_{\text{eff}} - N_{\text{fit}}$, with inclusive discrete index boundaries $\mathcal{D}_{\text{train-fit}} = [1, N_{\text{fit}}]$, purge gap $[N_{\text{fit}} + 1, N_{\text{fit}} + N_{\text{purge}}]$, and $\mathcal{D}_{\text{train-cal}} = [N_{\text{fit}} + N_{\text{purge}} + 1, N_{\text{tr}}]$ ($N_{\text{fit}} + N_{\text{purge}} + N_{\text{cal}} = N_{\text{tr}}$). Phase 1 must determine and document minimum usable fitting samples per baseline, minimum usable calibration samples for $\alpha \in \{0.01, 0.005, 0.001\}$, and whether each $\alpha$ is statistically supportable given actual $N_{\text{cal}}$ and the chosen quantile estimator; unsupported $\alpha$/model combinations must be marked unsupported and excluded from primary claims.
- **Threshold Calibration & Independence (`DEC-M3`):** Calibration observations in $\mathcal{D}_{\text{train-cal}}$ are **not** used to fit the forecasting model, scalers, feature transformations, or learned parameters; they are used **only** to compute out-of-sample calibration scores $S_{\text{cal}}$ and determine the threshold, preserving chronological ordering and the purge gap. Primary rule: empirical tail quantile $\tau_{\text{quant}}(\alpha) = Q_{1-\alpha}(S_{\text{cal}})$ at pre-registered $\alpha \in \{0.01, 0.005, 0.001\}$ (default $\alpha = 0.005$); secondary comparison: Robust MAD-Z $\tau_{\text{MAD}}(z_\alpha) = \operatorname{median}(S_{\text{cal}}) + z_\alpha \cdot 1.4826 \cdot \operatorname{MAD}(S_{\text{cal}})$ ($z_\alpha \in \{3.0, 4.0, 5.0\}$); non-stationary ablation: Causal Rolling MAD over $[t-W, t-1]$ frozen from $\mathcal{D}_{\text{train-cal}}$.
- **Strict Anti-Tuning & Leakage Prevention (`DEC-M3`, `DEC-M6`):** Fit all scalers, thresholds, and feature extractors exclusively on $\mathcal{D}_{\text{train-fit}}$; never optimize thresholds, window sizes, or hyperparameters against test labels or test $\operatorname{VUS-PR}$ / $\operatorname{PR-AUC}$. Forbid command reconstruction error in anomaly scores and enforce strict lag $\ell \ge 1$ for command inputs.
- **Causal vs. Offline Grouping (`DEC-M4`):** Evaluate Raw alarms ($k_{\text{on}}=1, g_{\max}=0$), Mode A **Causal** grouping (strictly $\le t$, tracking trigger timestamp $t_{\text{trig}}(E_j)$), and Mode B **Offline** grouping (retrospective forensic, $t_{\text{trig}}$ undefined `N/A`) in separated result tables.
- **Ablation Studies:** Systematically test paired telemetry-only vs. command-conditioned (`Ridge-AR` vs. `Ridge-ARX`) ablations, $\operatorname{IoU}$ thresholds $\{0.1, 0.3, 0.5\}$, and `P-2` / coalescing sensitivity (`DEC-M2`).

## Evaluation Metrics

Point Adjustment (PA) is **banned** (`DEC-M5`). All intervals use **inclusive discrete index semantics** $[a, b] = \{t \in \mathbb{Z} : a \le t \le b\}$ with length $|[a, b]| = b - a + 1$, intersection $|G_i \cap E_j| = \max(0,\; \min(e_i, b_j) - \max(s_i, a_j) + 1)$, $\operatorname{IoU}(G_i, E_j) = |G_i \cap E_j| / (|G_i| + |E_j| - |G_i \cap E_j|)$, and adjacency coalescing when $s_b \le e_a + 1$. Metrics are reported on deterministically coalesced disjoint evaluation intervals $\mathcal{G}$ ($M$ events) alongside original annotation counts $M_{\text{orig}}$ (`DEC-M2`), both micro-pooled and macro-averaged across channels:
- **Deterministic One-to-One Event Matching (`DEC-M5`):** Primary criterion $\operatorname{IoU}(G_i, E_j) \ge 0.1$ (with sensitivity analyses at $\{0.3, 0.5\}$), solved via the **Three-Stage Exact Integer Protocol**:
  1. *Stage 1 (Max-Cardinality):* Compute $m^* = \max_{\mathcal{M} \subseteq \mathcal{A}} |\mathcal{M}|$ on bipartite graph $(\mathcal{G}, \mathcal{E}, \mathcal{A}(\theta_{\text{IoU}}))$.
  2. *Stage 2 (Max-Intersection Min-Cost Max-Flow):* Solve exact integer Min-Cost Max-Flow with edge costs $-|G_i \cap E_j| \in \mathbb{Z}_{<0}$ and required flow $F = m^*$ to achieve $O^* = \max_{|\mathcal{M}|=m^*} \sum_{(i,j)\in\mathcal{M}} |G_i \cap E_j|$.
  3. *Stage 3 (Deterministic Lexicographic Tie-Breaking):* Sort $\mathcal{G}$ by $(s_i, e_i)$ and $\mathcal{E}$ by $(a_j, b_j)$; iterate $(i, j) \in \mathcal{A}$ in ascending lexicographic order, skipping any pair where $G_i$ or $E_j$ is already in $\mathcal{M}_{\text{lock}}$, and lock $(i, j)$ iff removing locked nodes from the residual graph yields $|\mathcal{M}_{\text{lock}}| + m_{\text{res}} = m^*$ and $\sum_{(u,v)\in\mathcal{M}_{\text{lock}}} |G_u \cap E_v| + O_{\text{res}} = O^*$.
- **Event Coverage vs. Localization Quality:** Report Event Coverage ($|G_i \cap E_j| \ge 1$) separately from Event Precision/Recall/$F_1$ at $\operatorname{IoU} \ge \{0.1, 0.3, 0.5\}$ and per-matched-event $\operatorname{IoU}$, recall-overlap, and precision-overlap distributions.
- **Event-Matching Edge Cases & Zero-Denominator Policy:** A metric is reported as `N/A` whenever its denominator is zero ($\operatorname{Precision}_{\text{ev}}$ undefined if $K = 0$; $\operatorname{Recall}_{\text{ev}}$ undefined if $M = 0$); $F_{1,\text{ev}}$ is `N/A` if either $\operatorname{Precision}_{\text{ev}}$ or $\operatorname{Recall}_{\text{ev}}$ is `N/A`, and $0$ when both are defined and zero:
  - *Zero predicted alerts ($K = 0$):* $\mathcal{M} = \emptyset$, $\operatorname{TP}_{\text{ev}} = 0$, $\operatorname{FP}_{\text{ev}} = 0$, $\operatorname{FN}_{\text{ev}} = M$; $\operatorname{Recall}_{\text{ev}} = 0$ (if $M > 0$, else `N/A`), $\operatorname{Precision}_{\text{ev}} = \text{N/A}$, $F_{1,\text{ev}} = \text{N/A}$.
  - *Zero ground-truth events ($M = 0$):* $\mathcal{M} = \emptyset$, $\operatorname{TP}_{\text{ev}} = 0$, $\operatorname{FN}_{\text{ev}} = 0$, $\operatorname{FP}_{\text{ev}} = K$; $\operatorname{Recall}_{\text{ev}} = \text{N/A}$, $\operatorname{Precision}_{\text{ev}} = 0$ (if $K > 0$, else `N/A`), $F_{1,\text{ev}} = \text{N/A}$.
  - *No eligible matching edges ($\mathcal{A} = \emptyset$ with $M > 0, K > 0$):* $m^* = 0, O^* = 0, \mathcal{M} = \emptyset, \operatorname{TP}_{\text{ev}} = 0, \operatorname{FP}_{\text{ev}} = K, \operatorname{FN}_{\text{ev}} = M$, $\operatorname{Precision}_{\text{ev}} = 0$, $\operatorname{Recall}_{\text{ev}} = 0$, $F_{1,\text{ev}} = 0$.
- **Alert Partition & Multiplicity Metrics:** Partition $K = |\mathcal{E}|$ into four mutually exclusive, exhaustive sets by strict priority order ($\mathcal{E}_{\text{matched}} \to \mathcal{E}_{\text{ov-det}} \to \mathcal{E}_{\text{sub}} \to \mathcal{E}_{\text{pure}}$):
  1. $\mathcal{E}_{\text{matched}}$: alerts in $\mathcal{M}$ ($|\mathcal{E}_{\text{matched}}| = \operatorname{TP}_{\text{ev}}$).
  2. $\mathcal{E}_{\text{ov-det}}$: unmatched alerts overlapping $\ge 1$ detected event $G_i \in \mathcal{G}_{\text{det}}$ ($|E_j \cap G_i| \ge 1$; an unmatched alert overlapping both a detected and an undetected event is classified here).
  3. $\mathcal{E}_{\text{sub}}$: remaining unmatched alerts overlapping $\ge 1$ undetected event $G_i \in \mathcal{G} \setminus \mathcal{G}_{\text{det}}$ ($|E_j \cap G_i| \ge 1$).
  4. $\mathcal{E}_{\text{pure}}$: alerts with $|E_j \cap G_i| = 0$ for all $G_i \in \mathcal{G}$.
  With $D = |\mathcal{G}_{\text{det}}| = |\mathcal{M}|$, $S_{\text{det}} = \sum_{G_i \in \mathcal{G}_{\text{det}}} |\mathcal{E}_{\text{det-hit}}(G_i)|$, binary ground-truth anomaly mask $y_t^{\text{true}} = \mathbb{I}(\exists G_i \in \mathcal{G} : t \in G_i) \in \{0, 1\}$ ($t \in [1, T]$) constructed after overlapping/adjacent original annotations $\mathcal{G}_{\text{orig}}$ are coalesced into $\mathcal{G}$, and normal samples defined by $y_t^{\text{true}} = 0$ ($N_{\text{norm}} = \sum_{t=1}^T (1 - y_t^{\text{true}})$):
  - $\operatorname{FI} = S_{\text{det}} / D$, $\operatorname{FEF} = |\{G_i \in \mathcal{G}_{\text{det}} : |\mathcal{E}_{\text{det-hit}}(G_i)| > 1\}| / D$, **Excess Overlap Incidence Ratio** $\operatorname{EOIR} = (S_{\text{det}} - D) / S_{\text{det}}$ (formerly `EAFR`; measures excess alert–event overlap incidences, not fraction of unmatched alerts), $\operatorname{OMI} = (\sum_{E_j \in \mathcal{E}_{\text{any-hit}}} |\mathcal{G}_{\text{hit}}(E_j)|) / |\mathcal{E}_{\text{any-hit}}|$, and $\operatorname{FA}_{\text{rate}} = (|\mathcal{E}_{\text{pure}}| / N_{\text{norm}}) \times 10^4$ (**pure false alarms per 10,000 normal samples**). All metrics report `N/A` on zero denominator ($D = 0 \implies S_{\text{det}} = 0 \implies \operatorname{FI}, \operatorname{FEF}, \operatorname{EOIR} = \text{N/A}$; $|\mathcal{E}_{\text{any-hit}}| = 0 \implies \operatorname{OMI} = \text{N/A}$; $N_{\text{norm}} = 0 \implies \operatorname{FA}_{\text{rate}} = \text{N/A}$).
- **Detection Delay (Causal Mode A Only):** For $(G_i, E_{\pi(i)}) \in \mathcal{M}$, $d_i = \max(0, t_{\text{trig}}(E_{\pi(i)}) - s_i) \in [0, \infty)$ and $\tilde{d}_i = d_i / L_i \in [0, \infty)$ (with $\operatorname{lead}_i = \max(0, s_i - t_{\text{trig}}(E_{\pi(i)}))$ audited separately). Report **Conditional Detection Delay** (Median, IQR, P90, Mean $\pm$ SD over $\mathcal{M}$, paired with $\operatorname{Recall}_{\text{ev}}$) separately from **Missed-Event Penalty Summaries** (unmatched count $M - |\mathcal{M}|$, miss rate $1 - \operatorname{Recall}_{\text{ev}}$, and missed-event durations $L_i$). Do not combine missed-event penalties of `1.0` with unbounded $\tilde{d}_i$ into an unqualified average.
- **Threshold-Free Diagnostics:** Report $\operatorname{VUS-PR}$ and $\operatorname{PR-AUC}$ strictly as threshold-free diagnostics (never tuned against).

## Reproducibility

All experiments will enforce end-to-end reproducibility:
- **Dataset Versioning & Provenance:** Cryptographic checksums (SHA-256), source URLs, and immutable raw data.
- **Configuration & Seed Tracking:** Versioned experiment configs (YAML/JSON) and fixed random seeds for all stochastic methods.
- **Model & Experiment Versioning:** Track git commit hashes, parameter sets, and split boundaries for every run.
- **Environment Tracking:** Pin Python and library versions in lockfiles/containers.

## Limitations

- **Dataset-Specific Behaviour & Phase 1A / Phase 1B Verification Status:** Findings on a single NASA dataset reflect mission-specific operational modes and sensor characteristics. Phase 1A audit confirmed: (a) `P-2` duplicate conflicting overlapping intervals in `labeled_anomalies.csv` (excluded from primary channel-level aggregates, with a separated coalesced-union sensitivity analysis and preserved original provenance); (b) `496,444` published evaluated values (including `P-2` twice) vs. `488,495` unique-channel evaluated values from the audited results CSV (distinguished explicitly without silent substitution); (c) verified Telemanom code behaviour (no array normalization, training-window shuffle leakage, noncausal test-window threshold optimization) distinct from README-documented test-set min/max scaling; (d) particularly short implied training lengths for `D-12` and `T-9` (requiring per-baseline and per-$\alpha$ feasibility verification in Phase 1B, with unsupported combinations excluded from primary claims); and (e) inability of the SMAP/MSL distributed benchmark to presently support verified synchronized cross-channel analysis or physical root-cause attribution (preserved as dataset limitations, not universal limitations of spacecraft telemetry research). Actual array scaling bounds remain **unverified locally** pending future authorized dataset acquisition and Phase 1B empirical execution (currently **Phase 1B preparation only is authorized; dataset acquisition and empirical execution are NOT AUTHORIZED**).
- **Label Quality:** Incomplete or noisy anomaly annotations can affect both supervised evaluation and false-positive accounting.
- **Generalization:** Prototype results cannot be assumed to generalize to other spacecraft without independent validation.
- **Computational Constraints:** Local workstation resources limit large-scale hyperparameter sweeps or heavy deep-learning architectures in the initial phase.
- **Interpretation Uncertainty:** Statistical anomalies indicate abnormal telemetry behaviour, not confirmed hardware or software failures.

## Expected Contributions

- **Engineering Contributions:** A modular, reproducible, open-research telemetry analysis prototype with provenance tracking, baseline benchmarks, and evidence-linked reporting.
- **Potential Research Contributions (Pending Validation):** Empirical comparison of baseline versus contextual/grouped anomaly detection on validated NASA telemetry, and structured evaluation of explainable evidence generation for spacecraft incident review. No novelty claims are made prior to literature review and experimental validation.
