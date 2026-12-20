# ORBIT Full ML Experiment

The terminal entrypoint is:

```bash
python3 -m backend.ml --seed 42 --output artifacts
```

It produces:

- `artifacts/orbit_full_ml_experiment.json` — machine-readable experiment configuration, algorithm comparison, per-channel metrics, provenance, and limitations.
- `artifacts/orbit_full_ml_experiment.md` — concise report source suitable for a technical report or presentation slides.

## Algorithms included

The experiment evaluates the approved synthetic baseline suite: global MAD, causal rolling MAD, first difference, Ridge-AR, Ridge-ARX with strictly lagged commands, windowed isolation forest, and two sanity controls. It also trains a shared pure neural anomaly classifier across all normalized ORBIT channels, alongside a temporal autoencoder comparison.

The primary reported percentage is event-level F1 at IoU 0.1, macro-averaged over synthetic channel evaluations. Precision, recall, event coverage, false-alarm rate, and causal detection delay are also recorded. The shared classifier uses a `12 -> 16 -> 1` tanh/sigmoid network, binary cross-entropy, 80 epochs, per-channel training normalization, synthetic labelled anomaly windows, and a threshold selected only on held-out training-validation windows.

## Data and interpretation boundary

The data source is `SYNTHETIC_MVP`, generated deterministically from a fixed seed. No NASA SMAP/MSL files are downloaded, extracted, or used. These outputs must not be described as real satellite-dataset validation or empirical NASA scores. The agentic report flow is a local deterministic retrieval → evaluation → report workflow; no external generative model is called.
