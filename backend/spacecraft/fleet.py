"""Deterministic, configuration-driven six-spacecraft synthetic fleet."""

from __future__ import annotations

from dataclasses import replace

from backend.spacecraft.models import FleetSpacecraftConfig
from backend.synthetic.engine import default_spacecraft_config
from backend.synthetic.models import (
    AnomalyScenario,
    AnomalyScenarioType,
    SpacecraftConfig,
)


_PROFILE_SCENARIOS: dict[str, tuple[AnomalyScenario, ...]] = {
    "ORBIT-SYNTH-02": (
        AnomalyScenario("TCS-PANEL-T", AnomalyScenarioType.DRIFT, 72, 112, 4.5, "medium"),
    ),
    "ORBIT-SYNTH-03": (
        AnomalyScenario("EPS-BUS-V", AnomalyScenarioType.STEP_SHIFT, 38, 63, -2.0, "high"),
    ),
    "ORBIT-SYNTH-04": (
        AnomalyScenario("ADCS-GYRO-X", AnomalyScenarioType.POINT_SPIKE, 48, 52, 1.5, "high"),
    ),
    "ORBIT-SYNTH-05": (
        AnomalyScenario(
            "COMMS-RF-PWR",
            AnomalyScenarioType.CONTEXTUAL_COMMAND_MISMATCH,
            105,
            128,
            3.5,
            "high",
        ),
    ),
    "ORBIT-SYNTH-06": (),
}


def synthetic_fleet_configs(seed: int = 42) -> tuple[FleetSpacecraftConfig, ...]:
    """Return six distinct deterministic profiles; all are explicitly synthetic."""
    base = default_spacecraft_config(seed=seed)
    profiles: list[FleetSpacecraftConfig] = [
        FleetSpacecraftConfig(
            spacecraft_id=base.spacecraft_id,
            display_name="ORBIT Synthetic Vehicle 01",
            profile_label="reference profile with four injected scenarios",
            seed_offset=0,
            config=base,
        )
    ]

    variations = {
        "ORBIT-SYNTH-02": (1.15, 1.10, 78.0, 2.0),
        "ORBIT-SYNTH-03": (0.90, 0.75, 48.0, 1.0),
        "ORBIT-SYNTH-04": (1.35, 1.65, 92.0, 1.5),
        "ORBIT-SYNTH-05": (1.05, 0.95, 66.0, 1.0),
        "ORBIT-SYNTH-06": (0.80, 0.55, 120.0, 2.5),
    }
    labels = {
        "ORBIT-SYNTH-02": "slow thermal cycle with elevated TCS drift scenario",
        "ORBIT-SYNTH-03": "low-noise power profile with EPS step scenario",
        "ORBIT-SYNTH-04": "higher-variance attitude profile with ADCS transient scenario",
        "ORBIT-SYNTH-05": "command-responsive communications profile with context scenario",
        "ORBIT-SYNTH-06": "low-noise nominal profile without injected fault scenarios",
    }

    for offset, (spacecraft_id, factors) in enumerate(variations.items(), start=1):
        amplitude_factor, noise_factor, period, sampling_interval = factors
        channels = tuple(
            replace(
                channel,
                baseline_amplitude=channel.baseline_amplitude * amplitude_factor,
                noise_std=channel.noise_std * noise_factor,
                period_steps=period,
                sampling_interval_s=sampling_interval,
            )
            for channel in base.channels
        )
        config = SpacecraftConfig(
            spacecraft_id=spacecraft_id,
            seed=seed + offset,
            channels=channels,
            anomalies=_PROFILE_SCENARIOS[spacecraft_id],
        )
        profiles.append(
            FleetSpacecraftConfig(
                spacecraft_id=spacecraft_id,
                display_name=f"ORBIT Synthetic Vehicle {offset + 1:02d}",
                profile_label=labels[spacecraft_id],
                seed_offset=offset,
                config=config,
            )
        )
    return tuple(profiles)
