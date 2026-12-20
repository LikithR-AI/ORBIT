"use client";

import { ProvenanceBadge, StatusPill } from "@/components/shared/badges";
import { DataState } from "@/components/shared/data-state";
import { PageBody, Panel } from "@/components/shared/page";
import { NAV } from "@/components/shell/app-shell";
import { useApiStatus, useFleet, useHealth, useIncidents } from "@/lib/api/hooks";
import type { HealthState, Spacecraft } from "@/lib/api/types";
import { HEALTH_STATES, SUBSYSTEMS } from "@/lib/api/types";
import { useSelectedSpacecraft, withSelection } from "@/lib/use-selected-spacecraft";
import { ArrowUpRight } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";

const PRINCIPLES = [
    "Analysis proposes; engineers retain authority.",
    "No commands are issued to any spacecraft.",
    "Telemetry is synthetic and labelled as such.",
    "Orbits are simulated or illustrative unless verified.",
    "No confidence probabilities are invented.",
    "Missing information is UNKNOWN, never HEALTHY.",
];

const STATUS_META: { status: HealthState; label: string }[] = [
    { status: "HEALTHY", label: "Healthy" },
    { status: "DEGRADED", label: "Degraded" },
    { status: "CRITICAL", label: "Critical" },
    { status: "UNKNOWN", label: "Unknown" },
];

export function MissionOverview() {
    const status = useApiStatus();
    const fleet = useFleet();
    const { selectedId } = useSelectedSpacecraft();
    const [healthById, setHealthById] = useState<Record<string, HealthState>>({});
    const reportHealth = useCallback((id: string, health: HealthState) => {
        setHealthById(current => (current[id] === health ? current : { ...current, [id]: health }));
    }, []);
    const selected = fleet.data?.find(sc => sc.id === selectedId);
    const statusCounts = useMemo(
        () =>
            HEALTH_STATES.reduce<Record<HealthState, number>>(
                (counts, state) => ({
                    ...counts,
                    [state]: Object.values(healthById).filter(value => value === state).length,
                }),
                { HEALTHY: 0, DEGRADED: 0, CRITICAL: 0, UNKNOWN: 0 },
            ),
        [healthById],
    );
    const healthReported = Object.keys(healthById).length > 0;
    const apiState = status.data ? "Online" : status.error ? "Unavailable" : "Checking";

    return (
        <PageBody className="relative">
            <section className="glass-panel relative min-h-[360px] overflow-hidden rounded-2xl p-6 md:p-8 xl:p-10">
                <div className="grid grid-cols-1 items-center gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(320px,0.82fr)] lg:gap-10">
                    <div className="relative z-10 flex max-w-2xl flex-col gap-6">
                        <div className="flex items-center gap-2">
                            <span className="size-1.5 rounded-full bg-primary shadow-[0_0_16px_rgba(216,121,255,0.9)]" />
                            <p className="section-kicker">Mission intelligence / live workspace</p>
                        </div>
                        <div className="flex flex-col gap-4">
                            <h1 className="max-w-xl text-balance text-3xl font-medium leading-[1.04] tracking-[-0.045em] md:text-6xl">
                                See what your spacecraft is telling you.
                            </h1>
                            <p className="max-w-xl text-pretty text-sm leading-7 text-muted-foreground md:text-base">
                                A calm operational layer for telemetry, anomalies, and evidence — so engineers can move
                                from signal to decision without losing context.
                            </p>
                        </div>
                        <div className="flex flex-wrap items-center gap-3">
                            <Link
                                href={withSelection("/fleet", selectedId)}
                                className="liquid-accent inline-flex items-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium text-primary-foreground transition-transform hover:-translate-y-0.5"
                            >
                                Enter fleet view
                                <ArrowUpRight className="size-4" aria-hidden />
                            </Link>
                            <Link
                                href={withSelection(selectedId ? "/spacecraft" : "/telemetry", selectedId)}
                                className="inline-flex items-center gap-2 rounded-lg border border-border/80 bg-background/30 px-4 py-2.5 text-sm text-foreground transition-colors hover:border-primary/35 hover:bg-background/50"
                            >
                                {selected ? `Inspect ${selected.name}` : "Read the telemetry"}
                            </Link>
                        </div>
                        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                            Synthetic data · illustrative orbit · engineer-led decisions
                        </p>
                    </div>

                    <div
                        className="relative z-0 -mt-16 h-[220px] overflow-visible sm:h-[260px] lg:mt-0 lg:h-[270px]"
                        role="img"
                        aria-label="Illustrative modular space station"
                    >
                        <img
                            src="/orbit-space-station.png"
                            alt="Illustrative modular space station with solar arrays"
                            className="station-image"
                        />
                    </div>

                </div>
            </section>

            <section aria-label="Mission summary" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                <MetricCard
                    label="Fleet in view"
                    value={fleet.data?.length ?? null}
                    detail="Records reported by ORBIT"
                />
                <MetricCard
                    label="Analysis link"
                    value={apiState}
                    detail={status.data?.version ? `ORBIT ${status.data.version}` : "Awaiting response"}
                />
                <MetricCard
                    label="Current focus"
                    value={selected?.name ?? "Fleet view"}
                    detail={selected?.id ?? "No spacecraft selected"}
                />
                <MetricCard
                    label="Evidence model"
                    value="Traceable"
                    detail="Synthetic data · no commands"
                />
            </section>

            <div className="grid min-w-0 gap-7 lg:grid-cols-2 xl:grid-cols-[minmax(0,1.45fr)_minmax(320px,0.75fr)]">
                <Panel
                    title="Fleet overview"
                    meta={<ProvenanceBadge provenance="synthetic" subject="Telemetry" />}
                    className="min-w-0"
                    bodyClassName="gap-5"
                >
                    <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
                        {STATUS_META.map(({ status: state, label }) => (
                            <div
                                key={state}
                                className="glass-panel-muted flex items-center justify-between rounded-lg px-3 py-3"
                            >
                                <div className="flex items-center gap-2">
                                    <span
                                        aria-hidden
                                        className={`status-rail ${state === "HEALTHY" ? "bg-healthy text-healthy" : state === "DEGRADED" ? "bg-degraded text-degraded" : state === "CRITICAL" ? "bg-critical text-critical" : "bg-unknown text-unknown"}`}
                                    />
                                    <span className="text-xs text-muted-foreground">{label}</span>
                                </div>
                                <span className="font-mono text-sm">{healthReported ? statusCounts[state] : "—"}</span>
                            </div>
                        ))}
                    </div>
                    <DataState
                        isLoading={fleet.isLoading}
                        error={fleet.error}
                        isEmpty={fleet.data?.length === 0}
                        emptyLabel="The ORBIT API reported no spacecraft."
                    >
                        <div className="overflow-x-auto">
                            <table className="w-full min-w-[720px] text-sm">
                                <caption className="sr-only">Spacecraft health and incident counts</caption>
                                <thead>
                                    <tr className="border-b border-border/70 text-left font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                                        <th scope="col" className="py-2 pr-4 font-normal">
                                            Spacecraft
                                        </th>
                                        <th scope="col" className="py-2 pr-4 font-normal">
                                            Overall
                                        </th>
                                        {SUBSYSTEMS.map(s => (
                                            <th key={s} scope="col" className="py-2 pr-4 font-normal">
                                                {s}
                                            </th>
                                        ))}
                                        <th scope="col" className="py-2 pr-4 font-normal">
                                            Incidents
                                        </th>
                                        <th scope="col" className="py-2 font-normal">
                                            <span className="sr-only">Actions</span>
                                        </th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {fleet.data?.map(sc => (
                                        <FleetRow key={sc.id} sc={sc} onHealth={reportHealth} />
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </DataState>
                </Panel>

                <Panel
                    title="Evidence posture"
                    meta={<span className="section-kicker text-[10px] text-muted-foreground">Evidence-led</span>}
                    className="min-w-0"
                >
                    <div className="flex flex-col gap-4">
                        <div className="rounded-lg border border-primary/15 bg-primary/[0.045] p-4">
                            <p className="section-kicker text-[10px]">Rule-based reasoning</p>
                            <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                                ORBIT presents deterministic detections and supporting evidence. Interpretations are
                                proposals for engineering review, never autonomous conclusions.
                            </p>
                        </div>
                        <ul className="grid gap-3">
                            {PRINCIPLES.slice(0, 4).map(principle => (
                                <li
                                    key={principle}
                                    className="flex gap-3 text-sm leading-relaxed text-muted-foreground"
                                >
                                    <span aria-hidden className="mt-2 size-1.5 shrink-0 rounded-full bg-primary/80" />
                                    {principle}
                                </li>
                            ))}
                        </ul>
                        <Link
                            href={withSelection("/reasoning", selectedId)}
                            className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
                        >
                            Open investigation workspace
                            <ArrowUpRight className="size-4" aria-hidden />
                        </Link>
                    </div>
                </Panel>
            </div>

            <Panel
                title="Mission workspaces"
                meta={<span className="font-mono text-[10px] text-muted-foreground">Choose your next signal</span>}
            >
                <nav aria-label="Mission workspaces" className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
                    {NAV.slice(1).map(({ href, label }, index) => (
                        <Link
                            key={href}
                            href={withSelection(href, selectedId)}
                            className="interactive-glass flex items-center gap-3 rounded-lg border border-border/60 bg-background/20 px-4 py-3 text-sm text-muted-foreground hover:text-foreground"
                        >
                            <span className="workspace-index" aria-hidden>{String(index + 1).padStart(2, "0")}</span>
                            <span>{label}</span>
                            <span aria-hidden className="ml-auto h-px w-5 bg-primary/40" />
                        </Link>
                    ))}
                </nav>
            </Panel>
        </PageBody>
    );
}

function MetricCard({
    label,
    value,
    detail,
}: {
    label: string;
    value: string | number | null;
    detail: string;
}) {
    return (
        <div className="glass-panel flex min-h-[124px] flex-col justify-between rounded-xl p-4">
            <div className="flex items-center justify-between">
                <span className="section-kicker text-[10px] text-muted-foreground">{label}</span>
                <span className="data-mark" aria-hidden>
                    <span />
                    <span />
                    <span />
                </span>
            </div>
            <div>
                <p className="mt-3 truncate text-2xl font-medium tracking-[-0.03em]">{value ?? "—"}</p>
                <p className="mt-1 truncate font-mono text-[10px] uppercase tracking-[0.08em] text-muted-foreground">
                    {detail}
                </p>
            </div>
        </div>
    );
}

function FleetRow({ sc, onHealth }: { sc: Spacecraft; onHealth: (id: string, status: HealthState) => void }) {
    const health = useHealth(sc.id);
    const incidents = useIncidents(sc.id);
    const unavailable = <span className="font-mono text-xs text-unknown">n/a</span>;

    useEffect(() => {
        if (health.data) onHealth(sc.id, health.data.overall.status);
    }, [health.data, onHealth, sc.id]);

    return (
        <tr className="border-b border-border/50 last:border-0">
            <th scope="row" className="py-3 pr-4 text-left font-normal">
                <div className="flex flex-col">
                    <span className="font-medium">{sc.name}</span>
                    <span className="font-mono text-[10px] text-muted-foreground">{sc.id}</span>
                </div>
            </th>
            <td className="py-3 pr-4">
                {health.data ? <StatusPill status={health.data.overall.status} /> : health.error ? unavailable : "…"}
            </td>
            {SUBSYSTEMS.map(key => (
                <td key={key} className="py-3 pr-4">
                    {health.data ? (
                        <StatusPill status={health.data.subsystems[key].status} />
                    ) : health.error ? (
                        unavailable
                    ) : (
                        "…"
                    )}
                </td>
            ))}
            <td className="py-3 pr-4 font-mono">
                {incidents.data ? incidents.data.length : incidents.error ? unavailable : "…"}
            </td>
            <td className="py-3 text-right">
                <Link href={withSelection("/spacecraft", sc.id)} className="text-xs text-primary hover:underline">
                    Workspace
                </Link>
            </td>
        </tr>
    );
}
