# ORBIT Pure Neural Training Guide

ORBIT's whole-spacecraft primary detector is a shared neural classifier:

```text
12 normalized telemetry samples
            ↓
16 tanh hidden neurons
            ↓
1 sigmoid anomaly probability
            ↓
threshold selected on validation windows
            ↓
anomaly intervals → incidents → health → reasoning → report
```

## What training does

1. Generates deterministic synthetic telemetry for every ORBIT channel.
2. Fits each channel's normalization from training telemetry only.
3. Creates 12-sample normal windows across all channels.
4. Creates labelled synthetic anomaly windows representing spikes, steps, drifts, and contextual deviations.
5. Trains one shared `12 -> 16 -> 1` MLP with tanh hidden activation, sigmoid output, binary cross-entropy, 80 epochs, and fixed seed.
6. Selects the probability threshold using held-out training-validation windows.
7. Scores the untouched test telemetry.
8. Groups consecutive neural alarms into anomaly events.
9. Sends those events through ORBIT's normal incident grouping, subsystem-health, reasoning, and report stages.

The test segment is not used to fit the network or choose its threshold.

## Train and see scores

```bash
cd /home/likes/Projects/ORBIT
python3 -m backend.ml --seed 42 --output artifacts
```

The command trains the full experiment and prints the score table. Readable output is saved to:

```bash
sed -n '1,160p' artifacts/orbit_full_ml_experiment.md
```

The primary whole-ORBIT neural result is shown as `D2_orbit_neural_classifier`.

## Run the backend with the pure neural detector

Terminal 1:

```bash
cd /home/likes/Projects/ORBIT
python3 -m backend.api.server
```

Terminal 2:

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/analysis/run \
  -H "Content-Type: application/json" \
  -d '{"spacecraft_id":"ORBIT-SYNTH-01","seed":42,"detector_method":"neural_classifier"}'
```

The response contains `detection_summary`, `incidents`, `subsystem_health`, and `reasoning`, all produced after the neural detector runs.

## False-alarm meaning

During labelled evaluation, a false alarm is a predicted interval that does not overlap a labelled anomaly interval. The report includes precision, recall, F1, event coverage, and `false_alarm_rate_per_10000`.

For unlabeled real telemetry, an alert cannot be proven false until an engineer or later ground-truth source reviews it. ORBIT therefore treats the neural output as engineering decision support, not an autonomous spacecraft command system.

## Current synthetic seed-42 result

The current shared pure neural classifier reports approximately:

- Precision: `64.29%`
- Recall: `100.00%`
- Event F1: `70.00%`
- False-alarm rate: `180.70` per 10,000 normal samples

These are synthetic-MVP results, not real NASA or operational spacecraft results.
