# ORBIT Synthetic Baseline Benchmark

## Scope and provenance

This is a deterministic **synthetic-only** experiment. It does not use or validate NASA SMAP/MSL or any external spacecraft data. The generator marks the dataset `SYNTHETIC_MVP` and `nasa_smap_msl_compatible=false`. Its results are software/algorithm smoke-test evidence, not spacecraft performance claims.

- Experiment ID: `SYNTH-735d6d8226271b78`
- Generator seed: `42`
- Generator version: `0.1.0-mvp`
- Python: `3.14.10`; Linux x86_64
- Git revision: `c3123d9e872265451d8b10b10f839930cb9f0062`; working tree was dirty, so the revision alone does not capture the experiment source state.
- Source fingerprint (SHA-256 over baseline, evaluation, preprocessing, synthetic Python modules, and shared index validation): `8a6e85065564d24e1085f3f2c29ab74f0abf453ed1f8fee35a91ca6478e053d5`
- Dataset: one configured synthetic spacecraft, four channels/subsystems, 300 training and 200 test samples per channel.
- Evaluation: event-level metrics at IoU thresholds `0.1`, `0.3`, and `0.5`; raw, causal, and offline modes are stored separately. Per-channel and per-subsystem summaries are retained in the generated report.

## Method and feasibility

The chronological split used maximum lag `5` and maximum window `10`, giving a purge gap of `10` samples. Per channel: train-fit `[1,232]`, purge `[233,242]`, train-cal `[243,300]` (`N_cal=58`). The empirical type-1 inverse-CDF quantile estimator requires at least `ceil(1/alpha)` calibration scores; therefore the minimum counts are 100, 200, and 1,000 for alpha `0.01`, `0.005`, and `0.001`. None is supported by this synthetic split. The report records each unsupported alpha; it does not silently use the test set to tune a threshold.

For this exploratory run only, non-random baselines use the DEC-M3 secondary Robust MAD-Z threshold (`z=3`) computed on train-cal. B0a uses its known `U(0,1)` score distribution with a declared upper-tail operating point `alpha=0.005`; it does not use MAD-Z. B0b directly predicts every eligible point positive. Causal and offline illustrative grouping use configured `g_max=2`; raw alarms use `k_on=1, g_max=0`. This synthetic grouping setting is recorded in the experiment configuration and is not asserted as a newly approved empirical methodology.

The report contains all three IoU thresholds and matched/unmatched events. Summary-table values below are macro means across channel-run records at primary IoU `0.1`; undefined values are omitted according to the N/A policy. False-alarm values are macro means of pure false alarms per 10,000 normal samples. Delay is the mean over matched causal events only; it is not combined with missed-event penalties. Runtime is mean elapsed baseline scoring time per channel-run, not total application latency.

Each summary also reports micro-pooled precision/recall/F1 at every IoU threshold. TP, FP, and FN are summed across the channels in the relevant spacecraft/channel/subsystem and mode **within each seed** before rates are calculated. The report retains those per-seed counts and rates, then summarizes the seed-level rates; independent seeds are not pooled together. Raw records preserve channel, spacecraft, mode, and seed identity. Existing macro means across channel-run records remain available alongside the micro summaries.

## Results

| Baseline                    | Precision | Recall |     F1 | Pure FA / 10k normal | Causal delay (samples) | Mean scoring time (s) |
| --------------------------- | --------: | -----: | -----: | -------------------: | ---------------------: | --------------------: |
| B0a Uniform Random (`R=30`) |    0.0000 | 0.0000 | 0.0000 |                52.41 |                    N/A |              0.000118 |
| B0b Constant Positive       |    0.7500 | 0.7500 | 0.7500 |                 0.00 |                  0.000 |              0.000064 |
| B1 Global MAD               |    1.0000 | 1.0000 | 1.0000 |                 0.00 |                  7.000 |              0.000198 |
| B2 Causal Rolling MAD       |    0.1875 | 1.0000 | 0.3063 |               287.34 |                  3.500 |              0.001464 |
| B3 Persistence / Diff-1     |    0.0192 | 0.2500 | 0.0357 |               254.21 |                  1.000 |              0.000150 |
| B4 Ridge-AR                 |    0.1013 | 1.0000 | 0.1830 |               491.91 |                  4.250 |              0.002507 |
| B5 Ridge-ARX                |    0.1312 | 1.0000 | 0.2292 |               397.72 |                  4.000 |              0.003224 |
| B6 IF-Window (`R=10`)       |    0.5259 | 0.8000 | 0.5753 |               133.59 |                  3.344 |              0.364357 |

The numbers vary by synthetic generator design and are intentionally not interpreted as evidence that any algorithm is generally superior. The report additionally includes seed/channel records, macro summaries, per-seed micro-pooled counts/rates, and per-channel/per-subsystem summaries with mean, standard deviation, median, and IQR for supported numerical metrics. Two post-fix seed-42 runs produced identical non-runtime output, including event counts, false-alarm values, delay values, and the new summaries; elapsed runtime is expected to vary.

## Implemented and deferred diagnostics

- Implemented: exact one-to-one event matching (maximum cardinality, maximum intersection, deterministic lexicographic tie-break), event TP/FP/FN and N/A precision/recall/F1 policy, localization overlap summaries, pure false-alarm partition and frozen FA-rate definition, and causal trigger-based delay. Raw and offline delay are N/A; missed-event durations remain separately reported.
- Implemented: the DEC-M5 alert/event multiplicity metrics FI, FEF, EOIR, and OMI, with their denominators and underlying detected-event/alert-incidence counts retained in each raw evaluation record. Zero denominators are reported as `N/A`; definitions remain those in `docs/RESEARCH_PLAN.md`.
- Implemented: integer-only inclusive index and count validation at evaluation, preprocessing, baseline, and synthetic-model boundaries. Booleans and fractional indices are rejected; valid first/last sample boundaries remain inclusive.
- Implemented: chronological split, per-channel interval coalescing, causal windows, lagged binary command validation, train-fit-only Ridge-AR/Ridge-ARX, global and causal rolling MAD, Diff-1, seeded Uniform Random, Constant Positive, and a standard path-length Isolation Forest implementation.
- Blocked by missing frozen formulas: PR-AUC and VUS-PR are returned as N/A. The methodology names these diagnostics but does not define the estimator or VUS construction; no approximation is substituted.
- Not implemented: the separate DEC-M3 Causal Rolling MAD _threshold-calibration ablation_. The frozen text does not specify enough detail to distinguish its rolling threshold state/window from B2's rolling score; it must not be conflated with B2.

## Reproduction

Run from the repository root; the JSON report is written to standard output:

```sh
python3 -m backend.baselines --seed 42 > /tmp/orbit-synthetic-baseline-42.json
```

This command uses only the Python standard library. No packages are installed. Run the Python suite with `python3 -m unittest discover -v` from the repository root.
