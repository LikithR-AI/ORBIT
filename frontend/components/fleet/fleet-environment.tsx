"use client";

import { MissionGlobe, type GlobeRenderStatus } from "@/components/globe";
import { SatelliteRegistrationForm } from "@/components/fleet/satellite-registration-form";
import { ProvenanceBadge, StatusPill } from "@/components/shared/badges";
import { DataState } from "@/components/shared/data-state";
import { GlassSelect } from "@/components/shared/glass-select";
import { KeyValue } from "@/components/shared/page";
import { useFleet, useFleetSummary, useHealth } from "@/lib/api/hooks";
import { type Provenance, SUBSYSTEMS } from "@/lib/api/types";
import { orbitalPeriodSeconds, toGlobeSpacecraft } from "@/lib/orbit/geometry";
import { useSelectedSpacecraft, withSelection } from "@/lib/use-selected-spacecraft";
import { cn } from "@/lib/utils";
import { Cloud, Crosshair, Globe2, Orbit, Pause, Play, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useMemo, useRef, useState } from "react";

const TIME_SCALES = [0, 1, 30, 120, 600] as const;

export function FleetEnvironment() {
    const fleet = useFleet();
    const summary = useFleetSummary();
    const { selectedId, setSelectedId } = useSelectedSpacecraft();
    const simRef = useRef(0);
    const [timeScale, setTimeScale] = useState<number>(120);
    const [lastScale, setLastScale] = useState<number>(120);
    const [showOrbits, setShowOrbits] = useState(true);
    const [showClouds, setShowClouds] = useState(true);
    const [showRings, setShowRings] = useState(false);
    const [resetSignal, setResetSignal] = useState(0);
    const [globeStatus, setGlobeStatus] = useState<GlobeRenderStatus>("loading");

    const craft = useMemo(() => (fleet.data ?? []).map(toGlobeSpacecraft), [fleet.data]);
    const selected = fleet.data?.find(s => s.id === selectedId) ?? null;
    const selectedGlobe = craft.find(c => c.id === selectedId) ?? null;
    const anyVerified = craft.some(c => c.orbitProvenance === "verified");

    return (
        <div className="relative flex h-full min-h-[560px] w-full flex-col lg:flex-row">
            <div className="relative min-h-[420px] flex-1 bg-[#02040a]">
                <MissionGlobe
                    craft={craft}
                    selectedId={selectedId}
                    onSelect={setSelectedId}
                    simRef={simRef}
                    timeScale={timeScale}
                    showOrbits={showOrbits}
                    showClouds={showClouds}
                    showReferenceRings={showRings}
                    resetSignal={resetSignal}
                    onStatus={setGlobeStatus}
                />

                <div className="pointer-events-none absolute inset-x-0 top-0 flex flex-wrap items-start justify-between gap-3 p-4">
                    <div className="pointer-events-auto flex max-w-md flex-col gap-1 rounded-md border border-degraded/40 bg-background/80 px-3 py-2 backdrop-blur">
                        <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-degraded">
                            {anyVerified ? "Mixed orbit provenance" : "Simulated / illustrative orbits"}
                        </p>
                        <p className="text-pretty text-xs leading-relaxed text-muted-foreground">
                            Spacecraft positions are not tracked. Orbits without validated data are generated
                            deterministically from each spacecraft ID for spatial context only. Dashed paths are
                            non-verified.
                        </p>
                    </div>
                    {fleet.error || fleet.isLoading || craft.length === 0 ? (
                        <div className="pointer-events-auto w-72 rounded-md bg-background/85 backdrop-blur">
                            <DataState
                                isLoading={fleet.isLoading}
                                error={fleet.error}
                                isEmpty={craft.length === 0}
                                compact
                                emptyLabel="The ORBIT API reported no spacecraft. Earth is shown without fleet."
                                loadingLabel="Loading fleet"
                            />
                        </div>
                    ) : null}
                </div>

                {globeStatus !== "ready" ? (
                    <div className="pointer-events-none absolute inset-x-0 bottom-16 flex justify-center px-4">
                        <div role="status" className="pointer-events-auto max-w-md rounded-md border border-degraded/40 bg-background/90 px-3 py-2 text-center backdrop-blur">
                            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-degraded">
                                {globeStatus === "loading" ? "Loading Earth renderer" : globeStatus === "webgl-unavailable" ? "WebGL unavailable" : "Earth renderer degraded"}
                            </p>
                            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                                {globeStatus === "loading"
                                    ? "Loading the Earth texture assets."
                                    : globeStatus === "webgl-unavailable"
                                      ? "The browser could not create a WebGL context."
                                      : "An Earth texture or shader failed, so a simplified fallback globe is shown."}
                            </p>
                        </div>
                    </div>
                ) : null}

                <div
                    role="toolbar"
                    aria-label="Globe controls"
                    className="absolute inset-x-0 bottom-0 flex flex-wrap items-center gap-2 p-4"
                >
                    <ControlButton label="Reset camera" onClick={() => setResetSignal(n => n + 1)} icon={RotateCcw} />
                    <ControlButton
                        label="Fleet view"
                        onClick={() => {
                            setSelectedId(null);
                            setResetSignal(n => n + 1);
                        }}
                        icon={Globe2}
                        pressed={!selectedId}
                    />
                    <span className="mx-1 h-6 w-px bg-border" aria-hidden />
                    <ControlButton
                        label={timeScale === 0 ? "Resume simulation" : "Pause simulation"}
                        onClick={() => {
                            if (timeScale === 0) setTimeScale(lastScale || 120);
                            else {
                                setLastScale(timeScale);
                                setTimeScale(0);
                            }
                        }}
                        icon={timeScale === 0 ? Play : Pause}
                    />
                    <label className="flex items-center gap-2 rounded-md border bg-background/85 px-2 py-1 font-mono text-[11px] text-muted-foreground backdrop-blur">
                        Sim rate
                        <GlassSelect
                            value={String(timeScale)}
                            onChange={value => setTimeScale(Number(value))}
                            ariaLabel="Simulation speed"
                            className="min-w-20"
                            placement="top"
                            options={TIME_SCALES.map(s => ({ value: String(s), label: s === 0 ? "paused" : `${s}x` }))}
                        />
                    </label>
                    <span className="mx-1 h-6 w-px bg-border" aria-hidden />
                    <ControlButton
                        label="Orbits"
                        onClick={() => setShowOrbits(v => !v)}
                        icon={Orbit}
                        pressed={showOrbits}
                    />
                    <ControlButton
                        label="Clouds"
                        onClick={() => setShowClouds(v => !v)}
                        icon={Cloud}
                        pressed={showClouds}
                    />
                    <ControlButton
                        label="LEO / MEO / GEO rings"
                        onClick={() => setShowRings(v => !v)}
                        icon={Crosshair}
                        pressed={showRings}
                    />
                </div>
            </div>

            <aside
                aria-label="Spacecraft details"
                className="flex w-full shrink-0 flex-col gap-4 overflow-y-auto border-t bg-sidebar p-4 lg:w-80 lg:border-t-0 lg:border-l"
            >
                <FleetStatus
                    summary={summary.data}
                    loading={summary.isLoading}
                    error={summary.error}
                    onSelect={setSelectedId}
                />
                <SatelliteRegistrationForm onRegistered={() => void fleet.mutate()} />
                {selected && selectedGlobe ? (
                    <SelectedDetails
                        id={selected.id}
                        name={selected.name}
                        mission={selected.mission}
                        provenance={selected.provenance}
                        orbitProvenance={selectedGlobe.orbitProvenance}
                        altitudeKm={selectedGlobe.elements.altitudeKm}
                        inclinationDeg={selectedGlobe.elements.inclinationDeg}
                    />
                ) : (
                    <FleetList
                        items={craft.map(c => ({ id: c.id, name: c.name }))}
                        onSelect={setSelectedId}
                        loading={fleet.isLoading}
                    />
                )}
            </aside>
        </div>
    );
}

function FleetStatus({
    summary,
    loading,
    error,
    onSelect,
}: {
    summary: ReturnType<typeof useFleetSummary>["data"];
    loading: boolean;
    error: ReturnType<typeof useFleetSummary>["error"];
    onSelect: (id: string) => void;
}) {
    return (
        <section
            aria-labelledby="fleet-status-title"
            className="rounded-md border border-border/70 bg-background/30 p-3"
        >
            <div className="mb-2 flex items-center justify-between gap-2">
                <h2
                    id="fleet-status-title"
                    className="font-mono text-[11px] uppercase tracking-[0.14em] text-muted-foreground"
                >
                    Synthetic fleet status
                </h2>
                {summary ? <StatusPill status={summary.fleetHealth} /> : null}
            </div>
            <DataState
                isLoading={loading}
                error={error}
                isEmpty={!summary?.members.length}
                compact
                loadingLabel="Computing six-spacecraft status"
                emptyLabel="No fleet summary is available."
            >
                {summary ? (
                    <>
                        <p className="mb-2 text-xs leading-relaxed text-muted-foreground">
                            {summary.spacecraftCount} configured spacecraft · highest detector count:{" "}
                            {summary.highestDetectionBurdenSpacecraft ?? "N/A"}.
                        </p>
                        <ul className="flex flex-col gap-1">
                            {summary.members.map(member => (
                                <li key={member.spacecraftId}>
                                    <button
                                        type="button"
                                        onClick={() => onSelect(member.spacecraftId)}
                                        className="flex w-full items-center justify-between gap-2 rounded-md border border-transparent px-2 py-1.5 text-left hover:border-border hover:bg-sidebar-accent"
                                    >
                                        <span className="min-w-0 truncate text-xs">{member.name}</span>
                                        <span className="flex shrink-0 items-center gap-2">
                                            <span
                                                className="font-mono text-[10px] text-muted-foreground"
                                                aria-label={`${member.detectionCount} detections, ${member.incidentCount} incidents`}
                                            >
                                                {member.detectionCount} / {member.incidentCount}
                                            </span>
                                            <StatusPill status={member.overallHealth} />
                                        </span>
                                    </button>
                                </li>
                            ))}
                        </ul>
                        <p className="mt-2 text-[10px] leading-relaxed text-muted-foreground">
                            Counts are synthetic detector outputs, not physical risk scores. Cross-spacecraft causality
                            is not inferred.
                        </p>
                    </>
                ) : null}
            </DataState>
        </section>
    );
}

function ControlButton({
    label,
    onClick,
    icon: Icon,
    pressed,
}: {
    label: string;
    onClick: () => void;
    icon: typeof Play;
    pressed?: boolean;
}) {
    return (
        <button
            type="button"
            onClick={onClick}
            aria-pressed={pressed}
            className={cn(
                "flex h-8 items-center gap-1.5 rounded-md border px-2.5 text-xs backdrop-blur transition-colors hover:border-primary/60",
                pressed
                    ? "liquid-accent border-transparent text-primary-foreground"
                    : "bg-background/85 text-muted-foreground",
            )}
        >
            <Icon className={cn("size-3.5", pressed && "text-primary")} aria-hidden />
            {label}
        </button>
    );
}

function FleetList({
    items,
    onSelect,
    loading,
}: {
    items: { id: string; name: string }[];
    onSelect: (id: string) => void;
    loading: boolean;
}) {
    return (
        <div className="flex flex-col gap-3">
            <div className="flex flex-col gap-1">
                <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-muted-foreground">
                    Global fleet view
                </p>
                <p className="text-sm leading-relaxed text-muted-foreground">
                    Select a spacecraft on the globe or below to fly to it and inspect subsystem status.
                </p>
            </div>
            {loading ? null : items.length === 0 ? (
                <p className="text-sm text-unknown">No spacecraft available.</p>
            ) : (
                <ul className="flex flex-col gap-1">
                    {items.map(c => (
                        <li key={c.id}>
                            <button
                                type="button"
                                onClick={() => onSelect(c.id)}
                                className="flex w-full items-center justify-between gap-2 rounded-md px-2 py-1.5 text-left text-sm hover:bg-sidebar-accent"
                            >
                                <span>{c.name}</span>
                                <span className="font-mono text-[11px] text-muted-foreground">{c.id}</span>
                            </button>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
}

function SelectedDetails(props: {
    id: string;
    name: string;
    mission: string | null;
    provenance: Provenance;
    orbitProvenance: Provenance;
    altitudeKm: number;
    inclinationDeg: number;
}) {
    const health = useHealth(props.id);
    const periodMin = orbitalPeriodSeconds(props.altitudeKm) / 60;

    return (
        <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-1">
                <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-primary">Spacecraft</p>
                <h2 className="text-lg font-semibold tracking-tight">{props.name}</h2>
                <p className="font-mono text-xs text-muted-foreground">{props.id}</p>
                <div className="mt-1 flex flex-wrap gap-1.5">
                    <ProvenanceBadge subject="Telemetry" provenance={props.provenance} />
                    <ProvenanceBadge subject="Orbit" provenance={props.orbitProvenance} />
                </div>
            </div>

            <dl className="flex flex-col">
                <KeyValue label="Mission" value={props.mission} mono={false} />
                <KeyValue
                    label={`Altitude (${props.orbitProvenance})`}
                    value={`${props.altitudeKm.toLocaleString()} km`}
                />
                <KeyValue
                    label={`Inclination (${props.orbitProvenance})`}
                    value={`${props.inclinationDeg.toFixed(1)}°`}
                />
                <KeyValue label="Circular period (derived)" value={`${periodMin.toFixed(1)} min`} />
            </dl>

            <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between">
                    <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-muted-foreground">
                        Subsystem status
                    </p>
                    {health.data ? <StatusPill status={health.data.overall.status} /> : null}
                </div>
                <DataState isLoading={health.isLoading} error={health.error} compact loadingLabel="Loading health">
                    <ul className="flex flex-col gap-1.5">
                        {SUBSYSTEMS.map(k => {
                            const s = health.data?.subsystems[k];
                            return (
                                <li key={k} className="flex flex-col gap-0.5 rounded-md border px-2.5 py-1.5">
                                    <div className="flex items-center justify-between">
                                        <span className="font-mono text-xs">{k}</span>
                                        <StatusPill status={s?.status ?? "UNKNOWN"} />
                                    </div>
                                    {s?.reasons[0] ? (
                                        <p className="line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                                            {s.reasons[0]}
                                        </p>
                                    ) : null}
                                </li>
                            );
                        })}
                    </ul>
                </DataState>
            </div>

            <div className="flex flex-col gap-1.5">
                <Link
                    href={withSelection("/spacecraft", props.id)}
                    className="liquid-accent rounded-md px-3 py-2 text-center text-sm font-medium text-primary-foreground"
                >
                    Open spacecraft workspace
                </Link>
                <Link
                    href={withSelection("/telemetry", props.id)}
                    className="rounded-md border px-3 py-2 text-center text-sm hover:bg-sidebar-accent"
                >
                    Analyse telemetry
                </Link>
            </div>
        </div>
    );
}
