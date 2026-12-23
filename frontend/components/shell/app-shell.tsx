"use client";

import { GlassSelect } from "@/components/shared/glass-select";
import { useApiStatus, useFleet } from "@/lib/api/hooks";
import { useSelectedSpacecraft, withSelection } from "@/lib/use-selected-spacecraft";
import { cn } from "@/lib/utils";
import {
    Activity,
    BrainCircuit,
    FileText,
    Globe2,
    HeartPulse,
    LayoutDashboard,
    MessageSquareText,
    Plus,
    LogOut,
    Satellite,
    Siren,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { type ReactNode } from "react";
import { clearLocalSession, getLocalSession } from "@/lib/auth";

export const NAV = [
    { href: "/", label: "Mission Overview", icon: LayoutDashboard },
    { href: "/fleet", label: "Earth & Fleet", icon: Globe2 },
    { href: "/satellites", label: "Add Satellite", icon: Satellite },
    { href: "/spacecraft", label: "Spacecraft Workspace", icon: Satellite },
    { href: "/telemetry", label: "Telemetry Analysis", icon: Activity },
    { href: "/incidents", label: "Incident Explorer", icon: Siren },
    { href: "/health", label: "Spacecraft Health", icon: HeartPulse },
    { href: "/reasoning", label: "Reasoning & Investigation", icon: BrainCircuit },
    { href: "/assistant", label: "AI Assistant", icon: MessageSquareText },
    { href: "/reports", label: "Engineering Reports", icon: FileText },
] as const;

export function AppShell({ children }: { children: ReactNode }) {
    return (
        <div className="mission-background relative flex h-dvh flex-col overflow-hidden">
            <div aria-hidden className="mission-grid pointer-events-none absolute inset-0 z-[1] opacity-40" />
            <div className="relative z-10 flex min-h-0 flex-1 flex-col">
            <TopBar />
            <div className="flex min-h-0 flex-1">
                <SideNav />
                <main id="main" className="relative min-h-0 min-w-0 flex-1 overflow-y-auto">
                    {children}
                </main>
            </div>
            </div>
        </div>
    );
}

function TopBar() {
    const { selectedId, setSelectedId } = useSelectedSpacecraft();
    const fleet = useFleet();
    const status = useApiStatus();

    const apiState = status.data ? "online" : status.error ? status.error.kind : "checking";
    const apiLabel =
        apiState === "online"
            ? `API online${status.data?.version ? ` · ${status.data.version.startsWith("v") ? status.data.version : `v${status.data.version}`}` : ""}`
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
                    <span className="font-display text-sm font-semibold tracking-[0.3em]">ORBIT</span>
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
                    <Link href={withSelection("/satellites", selectedId)} className="inline-flex h-8 items-center gap-1 rounded-md border border-primary/40 bg-primary/10 px-2.5 text-xs font-medium text-primary hover:bg-primary/20">
                        <Plus className="size-3.5" aria-hidden />
                        <span className="hidden sm:inline">Satellite</span>
                    </Link>
                </div>
            </div>
        </header>
    );
}

function SideNav() {
    const router = useRouter();
    const pathname = usePathname();
    const { selectedId } = useSelectedSpacecraft();
    const session = getLocalSession();

    return (
        <aside aria-label="Mission workspace navigation" className="liquid-surface flex w-16 shrink-0 flex-col border-r border-border/70 bg-sidebar/90 px-2 py-3 lg:w-64 lg:px-3">
            <div className="mb-3 hidden border-b border-border/70 px-2 pb-3 lg:block">
                <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">Mission workspace</p>
                {session?.username ? <p className="mt-1 truncate text-xs text-foreground">{session.username}</p> : null}
            </div>
            <nav aria-label="Mission workspace" className="flex flex-1 flex-col gap-1">
                {NAV.map(({ href, label, icon: Icon }) => {
                    const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
                    return (
                        <Link
                            key={href}
                            href={withSelection(href, selectedId)}
                            aria-label={label}
                            aria-current={active ? "page" : undefined}
                            title={label}
                            className={cn(
                                "liquid-link flex items-center gap-3 rounded-md border px-2.5 py-2 text-sm transition-colors",
                                active
                                    ? "border-primary/30 bg-sidebar-accent text-foreground"
                                    : "border-transparent text-muted-foreground hover:border-border hover:bg-sidebar-accent hover:text-foreground",
                            )}
                        >
                            <Icon className={cn("size-4 shrink-0", active ? "text-primary" : "text-muted-foreground")} aria-hidden />
                            <span className="hidden truncate lg:inline">{label}</span>
                        </Link>
                    );
                })}
            </nav>
            <button
                type="button"
                onClick={() => { void clearLocalSession(); router.replace('/login'); }}
                className="flex items-center gap-3 rounded-md border border-transparent px-2.5 py-2 text-sm text-critical hover:border-critical/30 hover:bg-critical/10"
                aria-label="Sign out"
                title="Sign out"
            >
                <LogOut className="size-4 shrink-0" aria-hidden />
                <span className="hidden lg:inline">Sign out</span>
            </button>
        </aside>
    );
}
