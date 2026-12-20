"""Dependency-free implementations of the DEC-M7 baseline score functions."""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Sequence

from backend.baselines.models import BaselineConfig, BaselineName, BaselineScores
from backend.indices import require_discrete_integer


@dataclass(frozen=True)
class _IsolationNode:
    size: int
    feature: int | None = None
    split: float | None = None
    left: _IsolationNode | None = None
    right: _IsolationNode | None = None


def _finite_series(values: Sequence[float]) -> tuple[float, ...]:
    result = tuple(float(value) for value in values)
    if not result:
        raise ValueError("telemetry series must not be empty")
    if not all(math.isfinite(value) for value in result):
        raise ValueError("telemetry values must all be finite")
    return result


def _commands_matrix(
    commands: Sequence[Sequence[int]] | None, expected_length: int
) -> tuple[tuple[int, ...], ...]:
    if commands is None:
        raise ValueError("commands are required for Ridge-ARX")
    if len(commands) != expected_length:
        raise ValueError("commands and telemetry must have equal lengths")
    rows: list[tuple[int, ...]] = []
    width: int | None = None
    for row in commands:
        converted: list[int] = []
        for value in row:
            if value not in (0, 1):
                raise ValueError("command values must be binary {0, 1}")
            converted.append(int(value))
        if width is None:
            width = len(converted)
        elif len(converted) != width:
            raise ValueError("command rows must have consistent widths")
        rows.append(tuple(converted))
    if not rows or not rows[0]:
        raise ValueError("Ridge-ARX requires at least one command column")
    return tuple(rows)


def _median_mad_scale(values: Sequence[float]) -> tuple[float, float]:
    center = statistics.median(values)
    mad = statistics.median(abs(value - center) for value in values)
    scale = 1.4826 * mad
    if scale == 0.0:
        raise ValueError("MAD scale is zero; this channel/window is unsupported by MAD scoring")
    return center, scale


def _solve_linear_system(matrix: list[list[float]], vector: list[float]) -> list[float]:
    """Solve a small dense system with deterministic partial-pivot Gaussian elimination."""
    n = len(vector)
    augmented = [row[:] + [vector[idx]] for idx, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(augmented[row][col]))
        if abs(augmented[pivot][col]) < 1e-12:
            raise ValueError("Ridge design matrix is singular or numerically unsupported")
        augmented[col], augmented[pivot] = augmented[pivot], augmented[col]
        divisor = augmented[col][col]
        for j in range(col, n + 1):
            augmented[col][j] /= divisor
        for row in range(n):
            if row == col:
                continue
            factor = augmented[row][col]
            for j in range(col, n + 1):
                augmented[row][j] -= factor * augmented[col][j]
    return [augmented[idx][n] for idx in range(n)]


def _ridge_fit(
    rows: Sequence[Sequence[float]], targets: Sequence[float], alpha: float
) -> tuple[tuple[float, ...], tuple[float, ...], float, float, tuple[float, ...]]:
    if not rows or len(rows) != len(targets):
        raise ValueError("Ridge fitting requires non-empty aligned rows and targets")
    width = len(rows[0])
    if width == 0 or any(len(row) != width for row in rows):
        raise ValueError("Ridge feature rows must have a consistent non-zero width")

    x_means = tuple(sum(row[col] for row in rows) / len(rows) for col in range(width))
    x_scales = tuple(
        math.sqrt(sum((row[col] - x_means[col]) ** 2 for row in rows) / len(rows)) or 1.0
        for col in range(width)
    )
    y_mean = sum(targets) / len(targets)
    y_scale = math.sqrt(sum((target - y_mean) ** 2 for target in targets) / len(targets)) or 1.0
    normalized = [
        [1.0] + [(row[col] - x_means[col]) / x_scales[col] for col in range(width)]
        for row in rows
    ]
    normalized_y = [(target - y_mean) / y_scale for target in targets]

    size = width + 1
    gram = [[0.0] * size for _ in range(size)]
    rhs = [0.0] * size
    for row, target in zip(normalized, normalized_y):
        for i in range(size):
            rhs[i] += row[i] * target
            for j in range(size):
                gram[i][j] += row[i] * row[j]
    for i in range(1, size):  # Leave the intercept unregularized.
        gram[i][i] += alpha
    weights = tuple(_solve_linear_system(gram, rhs))
    return x_means, x_scales, y_mean, y_scale, weights


def _ridge_predict(
    features: Sequence[float],
    fitted: tuple[tuple[float, ...], tuple[float, ...], float, float, tuple[float, ...]],
) -> float:
    means, scales, y_mean, y_scale, weights = fitted
    normalized = [1.0] + [(value - means[idx]) / scales[idx] for idx, value in enumerate(features)]
    return y_mean + y_scale * sum(weight * value for weight, value in zip(weights, normalized))


def _fit_ridge_scores(
    values: tuple[float, ...],
    n_fit: int,
    cfg: BaselineConfig,
    commands: tuple[tuple[int, ...], ...] | None,
) -> BaselineScores:
    is_arx = cfg.name == BaselineName.RIDGE_ARX
    if n_fit <= cfg.lag:
        raise ValueError(f"Ridge-AR requires n_fit > lag ({cfg.lag})")
    if is_arx and commands is None:
        raise ValueError("Ridge-ARX requires commands")

    rows: list[tuple[float, ...]] = []
    targets: list[float] = []
    for target_idx in range(cfg.lag, n_fit):
        features = list(values[target_idx - cfg.lag : target_idx])
        if is_arx and commands is not None:
            # Commands are strictly historical: default feature block is c[t-1].
            features.extend(commands[target_idx - 1])
        rows.append(tuple(features))
        targets.append(values[target_idx])
    fitted = _ridge_fit(rows, targets, cfg.ridge_alpha)

    result: list[float | None] = [None] * len(values)
    for target_idx in range(cfg.lag, len(values)):
        features = list(values[target_idx - cfg.lag : target_idx])
        if is_arx and commands is not None:
            features.extend(commands[target_idx - 1])
        result[target_idx] = abs(values[target_idx] - _ridge_predict(features, fitted))
    return BaselineScores(
        name=cfg.name,
        scores=tuple(result),
        fit_sample_count=len(rows),
        seed=cfg.seed,
        parameters={
            "lag": cfg.lag,
            "command_lag": 1 if is_arx else None,
            "ridge_alpha": cfg.ridge_alpha,
            "feature_scaling": "train-fit mean/std only",
            "target_scaling": "train-fit mean/std only",
        },
    )


def _causal_windows(values: Sequence[float], window_size: int) -> list[tuple[float, ...]]:
    return [tuple(values[end - window_size + 1 : end + 1]) for end in range(window_size - 1, len(values))]


def _average_path_correction(size: int) -> float:
    if size <= 1:
        return 0.0
    harmonic = sum(1.0 / idx for idx in range(1, size))
    return 2.0 * harmonic - 2.0 * (size - 1) / size


def _build_isolation_tree(
    samples: Sequence[tuple[float, ...]], rng: random.Random, height: int, limit: int
) -> _IsolationNode:
    if len(samples) <= 1 or height >= limit:
        return _IsolationNode(size=len(samples))
    width = len(samples[0])
    viable_features = [
        feature
        for feature in range(width)
        if min(sample[feature] for sample in samples) < max(sample[feature] for sample in samples)
    ]
    if not viable_features:
        return _IsolationNode(size=len(samples))
    feature = rng.choice(viable_features)
    lower = min(sample[feature] for sample in samples)
    upper = max(sample[feature] for sample in samples)
    split = rng.uniform(lower, upper)
    left_samples = [sample for sample in samples if sample[feature] < split]
    right_samples = [sample for sample in samples if sample[feature] >= split]
    if not left_samples or not right_samples:
        return _IsolationNode(size=len(samples))
    return _IsolationNode(
        size=len(samples),
        feature=feature,
        split=split,
        left=_build_isolation_tree(left_samples, rng, height + 1, limit),
        right=_build_isolation_tree(right_samples, rng, height + 1, limit),
    )


def _path_length(sample: Sequence[float], node: _IsolationNode, depth: int = 0) -> float:
    if node.feature is None or node.left is None or node.right is None:
        return depth + _average_path_correction(node.size)
    child = node.left if sample[node.feature] < node.split else node.right
    return _path_length(sample, child, depth + 1)


def _isolation_forest_scores(
    values: tuple[float, ...], n_fit: int, cfg: BaselineConfig
) -> BaselineScores:
    windows = _causal_windows(values, cfg.window_size)
    first_window_end = cfg.window_size - 1
    train_windows = [window for offset, window in enumerate(windows) if first_window_end + offset < n_fit]
    if len(train_windows) < 2:
        raise ValueError("IF-Window requires at least two causal train-fit windows")
    psi = min(cfg.max_samples, len(train_windows))
    max_height = math.ceil(math.log2(psi))
    rng = random.Random(cfg.seed)
    trees: list[_IsolationNode] = []
    for _ in range(cfg.n_trees):
        sample = rng.sample(train_windows, psi)
        trees.append(_build_isolation_tree(sample, rng, 0, max_height))

    correction = _average_path_correction(psi)
    result: list[float | None] = [None] * len(values)
    if correction <= 0:
        raise ValueError("IF-Window cannot score a degenerate training sample")
    for offset, window in enumerate(windows):
        point_idx = first_window_end + offset
        average_path = sum(_path_length(window, tree) for tree in trees) / len(trees)
        result[point_idx] = 2.0 ** (-average_path / correction)
    return BaselineScores(
        name=cfg.name,
        scores=tuple(result),
        fit_sample_count=len(train_windows),
        seed=cfg.seed,
        parameters={
            "window_size": cfg.window_size,
            "n_trees": cfg.n_trees,
            "max_samples": psi,
            "score": "standard isolation path-length score",
            "causal_window": "[t-W+1, ..., t]",
        },
    )


def score_baseline(
    config: BaselineConfig,
    telemetry: Sequence[float],
    n_fit: int,
    commands: Sequence[Sequence[int]] | None = None,
) -> BaselineScores:
    """Score one contiguous series while fitting learned state on its first n_fit points.

    The caller supplies train-fit followed by later train-cal/test observations in
    chronological order. No labels are accepted. Command-conditioned scores use
    only command values at indices strictly earlier than the scored target.
    """
    values = _finite_series(telemetry)
    n_fit = require_discrete_integer(n_fit, "n_fit", minimum=1)
    if not 1 <= n_fit <= len(values):
        raise ValueError("n_fit must be within the telemetry series")
    command_matrix = None
    if config.name == BaselineName.RIDGE_ARX:
        command_matrix = _commands_matrix(commands, len(values))

    if config.name == BaselineName.UNIFORM_RANDOM:
        rng = random.Random(config.seed)
        scores = tuple(rng.random() for _ in values)
        return BaselineScores(config.name, scores, 0, config.seed, {"seed": config.seed})
    if config.name == BaselineName.CONSTANT_POSITIVE:
        return BaselineScores(config.name, (1.0,) * len(values), 0, config.seed, {"decision": "all-positive"})
    if config.name == BaselineName.GLOBAL_MAD:
        center, scale = _median_mad_scale(values[:n_fit])
        scores = tuple(abs(value - center) / scale for value in values)
        return BaselineScores(config.name, scores, n_fit, config.seed, {"center": center, "scale": scale})
    if config.name == BaselineName.ROLLING_MAD:
        scores: list[float | None] = [None] * len(values)
        for target_idx in range(config.window_size, len(values)):
            center, scale = _median_mad_scale(values[target_idx - config.window_size : target_idx])
            scores[target_idx] = abs(values[target_idx] - center) / scale
        return BaselineScores(
            config.name,
            tuple(scores),
            0,
            config.seed,
            {"window_size": config.window_size, "window": "strictly prior [t-W, t-1]"},
        )
    if config.name == BaselineName.DIFF1:
        scores = tuple(None if idx == 0 else abs(values[idx] - values[idx - 1]) for idx in range(len(values)))
        return BaselineScores(config.name, scores, 0, config.seed, {"difference_lag": 1})
    if config.name in (BaselineName.RIDGE_AR, BaselineName.RIDGE_ARX):
        return _fit_ridge_scores(values, n_fit, config, command_matrix)
    if config.name == BaselineName.ISOLATION_FOREST:
        return _isolation_forest_scores(values, n_fit, config)
    raise ValueError(f"Unsupported baseline: {config.name}")
