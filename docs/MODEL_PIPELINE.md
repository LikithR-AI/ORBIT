# ORBIT Model Pipeline

Open this file in GitHub, VS Code with Mermaid support, or any Markdown viewer that renders Mermaid diagrams.

## End-to-end pipeline

```mermaid
flowchart LR
    A[Deterministic synthetic telemetry\nSYNTHETIC_MVP] --> B[Validation and provenance]
    B --> C[Chronological split\nfit / purge / calibration / test]
    C --> D{Model suite}

    D --> D1[Statistical ML\nGlobal MAD\nRolling MAD\nFirst difference]
    D --> D2[Regression ML\nRidge-AR\nRidge-ARX\nlagged commands only]
    D --> D3[Tree ML\nWindowed Isolation Forest]
    D --> D4[Deep learning\nTemporal autoencoder]
    D4 --> D5[Shared pure neural classifier\n12 -> 16 -> 1]

    D4 --> E1[12-sample window]
    E1 --> E2[Training mean/std normalization]
    E2 --> E3[Dense hidden layer\n6 tanh neurons]
    E3 --> E4[12-value reconstruction]
    E4 --> E5[Mean squared reconstruction error]

    D1 --> F[Training-calibration threshold]
    D2 --> F
    D3 --> F
    E5 --> F
    D5 --> F
    F --> G[Test anomaly scores]
    G --> H[Causal event grouping\ngap = 2]
    H --> I[Evaluation\nPrecision / Recall / F1\ncoverage / false alarms / delay]
    I --> J[JSON + Markdown report]
```

## Neural network internals

```mermaid
flowchart TB
    X[Telemetry window\n12 values] --> N[Normalize using\ntraining statistics]
    N --> H[Dense hidden layer\n6 tanh activations]
    H --> R[Dense reconstruction layer\n12 output values]
    X --> L[Compare input and output]
    R --> L[Mean squared error\nreconstruction score]
    L --> T[Threshold calibrated\nfrom held-out train-calibration scores]
    T --> Q[Anomaly alarm]
```

The autoencoder is implemented in [`backend/ml/autoencoder.py`](../backend/ml/autoencoder.py), and the whole-ORBIT pure neural classifier is implemented in [`backend/ml/classifier.py`](../backend/ml/classifier.py). The classifier's probability output is the direct input to anomaly grouping; no MAD or Isolation Forest score is used in its decision path.

## Agent workflow

```mermaid
sequenceDiagram
    participant User
    participant API as ORBIT API / CLI
    participant Agent as Local agent orchestrator
    participant Models as ML and neural models
    participant Report as Report generator

    User->>API: Run experiment with seed
    API->>Agent: Start evidence workflow
    Agent->>Agent: Retrieve provenance and configuration
    Agent->>Models: Train and evaluate model suite
    Models-->>Agent: Scores and evidence metrics
    Agent->>Agent: Rank algorithms and preserve limitations
    Agent->>Report: Generate JSON and Markdown
    Report-->>User: Experiment ID, metrics, report files
```

The current agent is a deterministic local workflow. It does not call an external LLM, invent conclusions, or issue spacecraft commands. Its trace is available in `agent_trace` in the JSON report.

## Where to inspect the implementation

| What you want to inspect | File or command |
|---|---|
| Neural network training and reconstruction | [`backend/ml/autoencoder.py`](../backend/ml/autoencoder.py) |
| Whole-ORBIT pure neural classifier | [`backend/ml/classifier.py`](../backend/ml/classifier.py) |
| Full experiment orchestration and metrics | [`backend/ml/experiment.py`](../backend/ml/experiment.py) |
| Classical ML algorithms | [`backend/baselines/algorithms.py`](../backend/baselines/algorithms.py) |
| Evaluation and event matching | [`backend/evaluation/metrics.py`](../backend/evaluation/metrics.py) |
| Backend API integration | [`backend/api/service.py`](../backend/api/service.py) |
| Actual seed-42 scores | [`artifacts/orbit_full_ml_experiment.md`](../artifacts/orbit_full_ml_experiment.md) |
| Run the complete pipeline | `python3 -m backend.ml --seed 42 --output artifacts` |
