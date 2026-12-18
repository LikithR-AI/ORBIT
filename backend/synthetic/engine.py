"""Deterministic Synthetic Spacecraft Telemetry Engine."""

from __future__ import annotations

import math
import random

from backend.synthetic.models import (
    AnomalyScenario,
    AnomalyScenarioType,
    ChannelConfig,
    ChannelDataset,
    GroundTruthInterval,
    SpacecraftConfig,
    Subsystem,
    SyntheticDataset,
    SyntheticProvenance,
)

GENERATOR_VERSION = "0.1.0-mvp"


class SyntheticTelemetryEngine:
    """Generates deterministic synthetic spacecraft telemetry and ground-truth labels."""

    def generate(self, config: SpacecraftConfig) -> SyntheticDataset:
        """Generate a complete synthetic dataset from the given configuration and seed."""
        rng = random.Random(config.seed)
        anomalies_by_channel: dict[str, list[AnomalyScenario]] = {}
        for scenario in config.anomalies:
            anomalies_by_channel.setdefault(scenario.channel_id, []).append(scenario)

        channels: dict[str, ChannelDataset] = {}
        for ch_cfg in config.channels:
            ch_anomalies = anomalies_by_channel.get(ch_cfg.channel_id, [])
            channels[ch_cfg.channel_id] = self._generate_channel(ch_cfg, ch_anomalies, rng)

        provenance = SyntheticProvenance(
            generator_version=GENERATOR_VERSION,
            seed=config.seed,
            spacecraft_id=config.spacecraft_id,
            is_synthetic=True,
            data_source_label="SYNTHETIC_MVP",
            nasa_smap_msl_compatible=False,
        )
        return SyntheticDataset(provenance=provenance, channels=channels)

    def _generate_channel(
        self,
        cfg: ChannelConfig,
        anomalies: list[AnomalyScenario],
        rng: random.Random,
    ) -> ChannelDataset:
        train_cmds = self._generate_commands(cfg.train_length, cfg.num_command_cols, rng)
        test_cmds = self._generate_commands(cfg.test_length, cfg.num_command_cols, rng)

        train_vals = self._generate_nominal_series(cfg, train_cmds, rng, phase_offset=0)
        test_vals = self._generate_nominal_series(
            cfg, test_cmds, rng, phase_offset=cfg.train_length
        )

        recorded_labels: list[GroundTruthInterval] = []
        for scenario in anomalies:
            self._validate_scenario_bounds(scenario, cfg.test_length, cfg.num_command_cols)
            self._inject_anomaly(test_vals, test_cmds, scenario)
            recorded_labels.append(
                GroundTruthInterval(
                    channel_id=cfg.channel_id,
                    start=scenario.start,
                    end=scenario.end,
                    scenario_type=scenario.scenario_type,
                    severity=scenario.severity,
                )
            )

        self._validate_finite(train_vals, cfg.channel_id, "train")
        self._validate_finite(test_vals, cfg.channel_id, "test")
        self._validate_commands(train_cmds, cfg.channel_id, "train")
        self._validate_commands(test_cmds, cfg.channel_id, "test")

        return ChannelDataset(
            channel_id=cfg.channel_id,
            subsystem=cfg.subsystem,
            unit=cfg.unit,
            sampling_interval_s=cfg.sampling_interval_s,
            train_telemetry=tuple(train_vals),
            train_commands=tuple(tuple(row) for row in train_cmds),
            test_telemetry=tuple(test_vals),
            test_commands=tuple(tuple(row) for row in test_cmds),
            ground_truth_intervals=tuple(recorded_labels),
        )

    @staticmethod
    def _generate_commands(
        length: int, num_cols: int, rng: random.Random
    ) -> list[list[int]]:
        if num_cols == 0:
            return [[] for _ in range(length)]
        commands: list[list[int]] = []
        state = [0] * num_cols
        for _ in range(length):
            for c in range(num_cols):
                if rng.random() < 0.05:
                    state[c] = 1 - state[c]
            commands.append(list(state))
        return commands

    @staticmethod
    def _generate_nominal_series(
        cfg: ChannelConfig,
        commands: list[list[int]],
        rng: random.Random,
        phase_offset: int,
    ) -> list[float]:
        values: list[float] = []
        for idx in range(len(commands)):
            t = phase_offset + idx
            seasonal = cfg.baseline_amplitude * math.sin(2.0 * math.pi * t / cfg.period_steps)
            # Strictly lagged command effect (lag >= 1 per DEC-M6)
            lagged_cmd = commands[idx - 1][0] if (idx >= 1 and cfg.num_command_cols > 0) else 0
            cmd_term = cfg.command_effect * lagged_cmd
            noise = rng.gauss(0.0, cfg.noise_std)
            values.append(cfg.baseline_mean + seasonal + cmd_term + noise)
        return values

    @staticmethod
    def _validate_scenario_bounds(
        scenario: AnomalyScenario, test_length: int, num_command_cols: int
    ) -> None:
        if scenario.end > test_length:
            raise ValueError(
                f"Anomaly [{scenario.start}, {scenario.end}] exceeds test_length={test_length} "
                f"for channel {scenario.channel_id}"
            )
        if (
            scenario.scenario_type == AnomalyScenarioType.CONTEXTUAL_COMMAND_MISMATCH
            and scenario.command_index >= num_command_cols
        ):
            raise ValueError(
                f"command_index={scenario.command_index} out of range for "
                f"num_command_cols={num_command_cols} on {scenario.channel_id}"
            )

    @staticmethod
    def _inject_anomaly(
        test_vals: list[float],
        test_cmds: list[list[int]],
        scenario: AnomalyScenario,
    ) -> None:
        start_idx = scenario.start - 1
        end_idx = scenario.end - 1
        length = end_idx - start_idx + 1

        if scenario.scenario_type == AnomalyScenarioType.POINT_SPIKE:
            mid = start_idx + length // 2
            test_vals[mid] += scenario.magnitude
        elif scenario.scenario_type == AnomalyScenarioType.STEP_SHIFT:
            for i in range(start_idx, end_idx + 1):
                test_vals[i] += scenario.magnitude
        elif scenario.scenario_type == AnomalyScenarioType.DRIFT:
            for offset, i in enumerate(range(start_idx, end_idx + 1)):
                frac = (offset + 1) / length
                test_vals[i] += scenario.magnitude * frac
        elif scenario.scenario_type == AnomalyScenarioType.CONTEXTUAL_COMMAND_MISMATCH:
            for i in range(start_idx, end_idx + 1):
                # Force command high at lagged step and invert/suppress expected response
                if i >= 1:
                    test_cmds[i - 1][scenario.command_index] = 1
                test_vals[i] -= scenario.magnitude

    @staticmethod
    def _validate_finite(values: list[float], channel_id: str, split: str) -> None:
        if not all(math.isfinite(v) for v in values):
            raise ValueError(f"Non-finite value detected in {channel_id} ({split})")

    @staticmethod
    def _validate_commands(
        commands: list[list[int]], channel_id: str, split: str
    ) -> None:
        for row in commands:
            for val in row:
                if val not in (0, 1):
                    raise ValueError(
                        f"Invalid command value {val} in {channel_id} ({split}); expected {{0, 1}}"
                    )


def default_spacecraft_config(seed: int = 42) -> SpacecraftConfig:
    """Return a default 4-subsystem synthetic spacecraft configuration."""
    return SpacecraftConfig(
        spacecraft_id="ORBIT-SYNTH-01",
        seed=seed,
        channels=(
            ChannelConfig(
                channel_id="EPS-BUS-V",
                subsystem=Subsystem.EPS,
                unit="V",
                train_length=300,
                test_length=200,
                baseline_mean=28.0,
                baseline_amplitude=0.4,
            ),
            ChannelConfig(
                channel_id="TCS-PANEL-T",
                subsystem=Subsystem.TCS,
                unit="degC",
                train_length=300,
                test_length=200,
                baseline_mean=20.0,
                baseline_amplitude=1.5,
            ),
            ChannelConfig(
                channel_id="ADCS-GYRO-X",
                subsystem=Subsystem.ADCS,
                unit="deg/s",
                train_length=300,
                test_length=200,
                baseline_mean=0.0,
                baseline_amplitude=0.05,
            ),
            ChannelConfig(
                channel_id="COMMS-RF-PWR",
                subsystem=Subsystem.COMMS,
                unit="dBm",
                train_length=300,
                test_length=200,
                baseline_mean=-65.0,
                baseline_amplitude=0.8,
            ),
        ),
        anomalies=(
            AnomalyScenario(
                channel_id="EPS-BUS-V",
                scenario_type=AnomalyScenarioType.STEP_SHIFT,
                start=40,
                end=65,
                magnitude=-2.5,
                severity="high",
            ),
            AnomalyScenario(
                channel_id="TCS-PANEL-T",
                scenario_type=AnomalyScenarioType.DRIFT,
                start=80,
                end=120,
                magnitude=6.0,
                severity="medium",
            ),
            AnomalyScenario(
                channel_id="ADCS-GYRO-X",
                scenario_type=AnomalyScenarioType.POINT_SPIKE,
                start=50,
                end=52,
                magnitude=1.8,
                severity="critical",
            ),
            AnomalyScenario(
                channel_id="COMMS-RF-PWR",
                scenario_type=AnomalyScenarioType.CONTEXTUAL_COMMAND_MISMATCH,
                start=110,
                end=135,
                magnitude=4.0,
                severity="high",
                command_index=0,
            ),
        ),
    )
