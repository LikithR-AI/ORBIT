"use client";

import { useApiStatus, useFleet } from "@/lib/api/hooks";
import { GlassSelect } from "@/components/shared/glass-select";
import { useSelectedSpacecraft, withSelection } from "@/lib/use-selected-spacecraft";
import { cn } from "@/lib/utils";
import {
    Activity,
    BrainCircuit,
    FileText,
    Globe2,
    HeartPulse,
    LayoutDashboard,
    Satellite,
    Siren,
    Sparkles,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

export const NAV = [
    { href: "/", label: "Mission Overview", icon: LayoutDashboard },
    { href: "/fleet", label: "Earth & Fleet", icon: Globe2 },
    { href: "/spacecraft", label: "Spacecraft Workspace", icon: Satellite },
    { href: "/telemetry", label: "Telemetry Analysis", icon: Activity },
    { href: "/incidents", label: "Incident Explorer", icon: Siren },
    { href: "/health", label: "Spacecraft Health", icon: HeartPulse },
    { href: "/reasoning", label: "Reasoning & Investigation", icon: BrainCircuit },
    { href: "/reports", label: "Engineering Reports", icon: FileText },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
    return (
        <div className="relative flex h-dvh flex-col overflow-hidden bg-background">
            <div aria-hidden className="mission-grid pointer-events-none absolute inset-0 opacity-40" />
            <TopBar />
            <div className="flex min-h-0 flex-1">
                <SideNav />
                <main id="main" className="relative min-h-0 min-w-0 flex-1 overflow-y-auto">
                    {children}
                </main>
            </div>
        </div>
    );
}

function SideNav() {
    const pathname = usePathname();
    const { selectedId } = useSelectedSpacecraft();
    return (
        <nav
            aria-label="Primary"
            className="glass-panel-muted z-10 hidden w-64 shrink-0 flex-col border-y-0 border-l-0 border-r lg:flex"
        >
            <div className="flex items-center gap-2 px-5 pb-2 pt-6">
                <Sparkles className="size-3.5 text-primary" aria-hidden />
                <span className="section-kicker text-[10px] text-muted-foreground">Mission workspace</span>
            </div>
            <ul className="flex flex-col gap-1 p-3">
                {NAV.map(({ href, label, icon: Icon }) => {
                    const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
                    return (
                        <li key={href}>
                            <Link
                                href={withSelection(href, selectedId)}
                                aria-current={active ? "page" : undefined}
                                className={cn(
                                    "interactive-glass flex items-center gap-3 rounded-lg border border-transparent px-3 py-2.5 text-sm transition-colors",
                                    active
                                        ? "border-primary/20 bg-sidebar-accent text-foreground"
                                        : "text-muted-foreground hover:text-foreground",
                                )}
                            >
                                <Icon className={cn("size-4", active && "text-primary")} aria-hidden />
                                {label}
                            </Link>
                        </li>
                    );
                })}
            </ul>
            <div className="m-3 mt-auto flex flex-col gap-2 rounded-lg border border-degraded/20 bg-degraded/5 p-4 text-xs leading-relaxed text-muted-foreground">
                <p className="font-mono uppercase tracking-[0.16em] text-degraded">Synthetic telemetry</p>
                <p>
                    ORBIT analyses synthetic data. Orbits shown are illustrative. Analysis proposes; engineers retain
                    authority. No commands are issued to any spacecraft.
                </p>
            </div>
        </nav>
    );
}

function TopBar() {
    const pathname = usePathname();
    const { selectedId, setSelectedId } = useSelectedSpacecraft();
    const fleet = useFleet();
    const status = useApiStatus();

    const apiState = status.data ? "online" : status.error ? status.error.kind : "checking";
    const apiLabel =
        apiState === "online"
            ? `API online${status.data?.version ? ` · v${status.data.version}` : ""}`
            : apiState === "not_configured"
              ? "API not configured"
              : apiState === "checking"
                ? "Checking API"
                : "API unavailable";

    return (
        <header className="glass-panel z-20 flex shrink-0 flex-col rounded-none border-x-0 border-t-0">
            <div className="flex min-h-16 items-center gap-4 px-4 md:px-6">
                <a href="#main" className="sr-only focus:not-sr-only">
                    Skip to content
                </a>
                <Link href={withSelection("/", selectedId)} className="group flex items-center gap-3">
                    <span className="flex size-8 items-center justify-center rounded-full border border-primary/35 bg-primary/10 text-primary transition-transform group-hover:rotate-12">
                        <span className="size-2 rounded-full bg-primary shadow-[0_0_18px_rgba(216,121,255,0.9)]" />
                    </span>
                    <span className="font-mono text-sm font-semibold tracking-[0.3em]">ORBIT</span>
                    <span className="hidden font-mono text-[10px] tracking-[0.18em] text-muted-foreground sm:inline">
                        M.01
                    </span>
                </Link>
                <span className="hidden border-l border-border pl-4 text-xs text-muted-foreground xl:inline">
                    Operational Reasoning and Behaviour Intelligence for Spacecraft Telemetry
                </span>

                <div className="ml-auto flex items-center gap-3">
                    <label className="hidden items-center gap-2 text-xs text-muted-foreground sm:flex">
                        <span className="hidden sm:inline">Spacecraft</span>
                        <GlassSelect
                            value={selectedId ?? ""}
                            onChange={value => setSelectedId(value || null)}
                            disabled={!fleet.data?.length}
                            ariaLabel="Select spacecraft"
                            className="w-full max-w-44"
                            options={[
                                { value: "", label: fleet.data?.length ? "Fleet (none selected)" : "No fleet data" },
                                ...(fleet.data?.map(sc => ({ value: sc.id, label: sc.name })) ?? []),
                            ]}
                        />
                    </label>
                    <span
                        role="status"
                        className="flex items-center gap-2 rounded-full border border-healthy/20 bg-healthy/5 px-3 py-1.5 font-mono text-[10px] text-muted-foreground"
                    >
                        <span
                            aria-hidden
                            className={cn(
                                "size-1.5 rounded-full",
                                apiState === "online"
                                    ? "bg-healthy"
                                    : apiState === "checking"
                                      ? "bg-unknown"
                                      : "bg-critical",
                            )}
                        />
                        {apiLabel}
                    </span>
                </div>
            </div>
            <nav
                aria-label="Sections"
                className="flex gap-1 overflow-x-auto border-t border-border/70 px-2 py-2 lg:hidden"
            >
                {NAV.map(({ href, label }) => {
                    const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
                    return (
                        <Link
                            key={href}
                            href={withSelection(href, selectedId)}
                            aria-current={active ? "page" : undefined}
                            className={cn(
                                "whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs",
                                active ? "bg-sidebar-accent text-foreground" : "text-muted-foreground",
                            )}
                        >
                            {label}
                        </Link>
                    );
                })}
            </nav>
        </header>
    );
}
