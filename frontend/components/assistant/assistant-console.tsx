"use client";

import { endpoints, PROXY_PREFIX } from "@/lib/api/endpoints";
import { parseAssistantResponse } from "@/lib/api/parse";
import type { AssistantResponse } from "@/lib/api/types";
import { getAuthToken } from "@/lib/auth";
import { useSelectedSpacecraft } from "@/lib/use-selected-spacecraft";
import { ArrowUp, BookOpen, Bot, CircleHelp, Database, Search, Sparkles, UserRound } from "lucide-react";
import { FormEvent, useState } from "react";

const SUGGESTIONS = [
    "What is happening to ORBIT-SYNTH-01?",
    "Show telemetry evidence for EPS-BUS-V on ORBIT-SYNTH-01.",
    "Compare synthetic anomaly burden across the fleet.",
    "Explain the thermal subsystem on ORBIT-SYNTH-02.",
];

type ChatMessage =
    | { id: string; role: "user"; text: string }
    | { id: string; role: "assistant"; response: AssistantResponse };

export function AssistantConsole() {
    const { selectedId } = useSelectedSpacecraft();
    const [query, setQuery] = useState("");
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [error, setError] = useState<string | null>(null);
    const [loading, setLoading] = useState(false);
    const [suggestionSearch, setSuggestionSearch] = useState("");

    async function submit(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        const normalized = query.trim();
        if (!normalized) {
            setError("Enter an investigation question first.");
            return;
        }
        if (normalized.length > 1000) {
            setError("Questions are limited to 1,000 characters.");
            return;
        }

        setLoading(true);
        setError(null);
        const messageId = `${Date.now()}-${Math.random()}`;
        setMessages(current => [...current, { id: messageId, role: "user", text: normalized }]);
        try {
            const response = await fetch(`${PROXY_PREFIX}${endpoints.assistantQuery()}`, {
                method: "POST",
                headers: {
                    Accept: "application/json",
                    "Content-Type": "application/json",
                    ...(getAuthToken() ? { Authorization: `Bearer ${getAuthToken()}` } : {}),
                },
                body: JSON.stringify({ query: normalized, ...(selectedId ? { spacecraft_id: selectedId } : {}) }),
                cache: "no-store",
            });
            const payload: unknown = await response.json();
            if (!response.ok) {
                const apiError =
                    typeof payload === "object" && payload !== null
                        ? (payload as { error?: { message?: string } }).error
                        : undefined;
                throw new Error(apiError?.message ?? `ORBIT returned HTTP ${response.status}.`);
            }
            const parsed = parseAssistantResponse(payload);
            setMessages(current => [...current, { id: `${messageId}-answer`, role: "assistant", response: parsed }]);
            setQuery("");
        } catch (reason) {
            setError(reason instanceof Error ? reason.message : "The assistant request failed.");
        } finally {
            setLoading(false);
        }
    }

    const filteredSuggestions = SUGGESTIONS.filter(suggestion => suggestion.toLowerCase().includes(suggestionSearch.toLowerCase()));

    return (
        <section aria-labelledby="assistant-prompt-title" className="glass-panel flex min-h-[calc(100dvh-8rem)] flex-col overflow-hidden rounded-2xl">
            <header className="flex items-center gap-3 border-b border-border/70 px-5 py-4 md:px-7">
                <span className="flex size-11 shrink-0 items-center justify-center rounded-full border border-primary/35 bg-primary/15 text-primary shadow-[0_0_24px_rgba(216,121,255,0.18)]" aria-hidden>
                    🛰️
                </span>
                <div>
                    <p className="section-kicker">ORBIT Assistant</p>
                    <h2 id="assistant-prompt-title" className="mt-1 text-lg font-medium">Ask Nova about your satellites</h2>
                    <p className="text-xs text-muted-foreground">Evidence-grounded workspace search · no spacecraft commands</p>
                </div>
                <span className="ml-auto hidden rounded-full border border-healthy/25 bg-healthy/5 px-2.5 py-1 font-mono text-[10px] text-healthy sm:inline">ONLINE · READ ONLY</span>
            </header>

            <div className="min-h-0 flex-1 space-y-5 overflow-y-auto px-4 py-5 md:px-7" aria-live="polite">
                {messages.length === 0 ? (
                    <div className="flex max-w-2xl items-start gap-3">
                        <span className="flex size-8 shrink-0 items-center justify-center rounded-full border border-primary/25 bg-primary/10 text-primary"><Bot className="size-4" aria-hidden /></span>
                        <div className="rounded-2xl rounded-tl-sm border border-border/70 bg-background/40 px-4 py-3 text-sm leading-relaxed">
                            I’m Nova, your ORBIT satellite intelligence assistant. Ask about a selected spacecraft, telemetry channel, health, incidents, registered facts, or the synthetic fleet.
                        </div>
                    </div>
                ) : null}
                {messages.map(message => message.role === "user" ? (
                    <div key={message.id} className="ml-auto flex max-w-2xl items-start justify-end gap-3">
                        <div className="rounded-2xl rounded-tr-sm border border-primary/25 bg-primary/10 px-4 py-3 text-sm leading-relaxed">{message.text}</div>
                        <span className="flex size-8 shrink-0 items-center justify-center rounded-full border border-border bg-background/60 text-muted-foreground"><UserRound className="size-4" aria-hidden /></span>
                    </div>
                ) : (
                    <div key={message.id} className="flex max-w-3xl items-start gap-3">
                        <span className="flex size-8 shrink-0 items-center justify-center rounded-full border border-primary/25 bg-primary/10 text-primary"><Bot className="size-4" aria-hidden /></span>
                        <div className="min-w-0 flex-1"><ResponsePanel response={message.response} /></div>
                    </div>
                ))}
                {loading ? <div className="flex items-center gap-3 text-xs text-muted-foreground"><span className="flex size-8 items-center justify-center rounded-full border border-primary/25 bg-primary/10 text-primary"><Sparkles className="size-4 animate-pulse" aria-hidden /></span>Nova is retrieving evidence…</div> : null}
                {error ? <p role="alert" className="rounded-md border border-critical/30 bg-critical/5 px-3 py-2 text-sm text-critical">{error}</p> : null}
            </div>

            <div className="border-t border-border/70 bg-background/25 px-4 py-4 md:px-7">
                <div className="mb-3 flex items-center gap-2">
                    <Search className="size-3.5 text-muted-foreground" aria-hidden />
                    <input value={suggestionSearch} onChange={event => setSuggestionSearch(event.target.value)} placeholder="Search frequent satellite questions…" className="glass-control h-8 min-w-0 flex-1 rounded-md border px-2.5 text-xs outline-none" aria-label="Search frequent satellite questions" />
                </div>
                <div className="mb-4 flex flex-wrap gap-2">
                    {filteredSuggestions.map(suggestion => <button key={suggestion} type="button" onClick={() => setQuery(suggestion)} className="rounded-full border border-border/80 px-3 py-1.5 text-left text-xs text-muted-foreground transition-colors hover:border-primary/50 hover:text-foreground">{suggestion}</button>)}
                    {!filteredSuggestions.length ? <p className="text-xs text-muted-foreground">No matching frequent question. Type your own question below.</p> : null}
                </div>
                <form onSubmit={submit} className="flex items-end gap-3">
                    <div className="min-w-0 flex-1"><label htmlFor="assistant-query" className="sr-only">Investigation question</label><textarea id="assistant-query" value={query} onChange={event => setQuery(event.target.value)} maxLength={1000} rows={2} placeholder="Ask Nova about a satellite, subsystem, incident, channel, or fleet…" className="glass-control min-h-20 w-full resize-none rounded-xl border px-3 py-3 text-sm leading-relaxed placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring" aria-describedby="assistant-query-help" /><p id="assistant-query-help" className="mt-1 text-[10px] text-muted-foreground">{selectedId ? `Selected context: ${selectedId}` : "Include a spacecraft ID or ask a fleet question."} · {query.length}/1000</p></div>
                    <button type="submit" disabled={loading} aria-label="Send question" className="inline-flex size-11 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"><ArrowUp className="size-4" aria-hidden /></button>
                </form>
            </div>
        </section>
    );
}

function ResponsePanel({ response }: { response: AssistantResponse }) {
    return (
        <article className="glass-panel flex flex-col gap-5 rounded-xl p-5 md:p-6">
            <header className="flex flex-wrap items-center justify-between gap-2 border-b border-border/70 pb-3">
                <div>
                    <p className="section-kicker">Retrieved response</p>
                    <h2 className="mt-1 text-base font-medium">{response.provider.replaceAll("_", " ")}</h2>
                </div>
                <span className="rounded-full border border-degraded/30 bg-degraded/5 px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider text-degraded">
                    Synthetic only
                </span>
            </header>

            <p className="text-sm leading-relaxed">{response.answer}</p>
            <FactList title="Observed facts" icon={Database} values={response.observedFacts} />
            {response.retrievedFacts.length ? (
                <section>
                    <h3 className="mb-2 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                        <BookOpen className="size-3.5" aria-hidden /> Registered facts with source
                    </h3>
                    <ul className="flex flex-col gap-1.5">
                        {response.retrievedFacts.slice(0, 12).map((fact, index) => (
                            <li
                                key={`${String(fact.entity_id)}-${String(fact.field)}-${index}`}
                                className="rounded-md border border-border/70 px-3 py-2 text-xs"
                            >
                                <span className="font-mono text-primary">
                                    {String(fact.entity_id)} · {String(fact.field)}
                                </span>
                                <span className="ml-2 break-all text-foreground">{String(fact.value)}</span>
                                <span className="mt-1 block text-[10px] text-muted-foreground">
                                    Source: {String(fact.source_reference ?? fact.source_id ?? "not recorded")}
                                </span>
                            </li>
                        ))}
                    </ul>
                </section>
            ) : null}
            <FactList title="Model outputs" icon={Sparkles} values={response.modelOutputs.map(summarizeModelOutput)} />
            <FactList title="Engineering hypotheses" icon={CircleHelp} values={response.hypotheses} />
            <FactList title="Unknowns and limitations" icon={CircleHelp} values={response.unknowns} />
            <FactList title="Recommended checks" icon={CircleHelp} values={response.recommendations} />

            <section>
                <h3 className="mb-2 font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                    References
                </h3>
                {response.references.length ? (
                    <ul className="flex flex-wrap gap-1.5">
                        {response.references.map((reference, index) => (
                            <li
                                key={`${reference.type}-${reference.id}-${index}`}
                                className="rounded-md border border-border/70 px-2 py-1 font-mono text-[10px]"
                            >
                                {reference.type}: {reference.id}
                            </li>
                        ))}
                    </ul>
                ) : (
                    <p className="text-xs text-muted-foreground">No references returned.</p>
                )}
            </section>
            <p className="border-t border-border/70 pt-3 text-xs leading-relaxed text-muted-foreground">
                {response.disclaimer}
            </p>
        </article>
    );
}

function summarizeModelOutput(output: Record<string, unknown>): string {
    const detections = Array.isArray(output.detections) ? output.detections : null;
    if (detections) {
        const intervals = detections.slice(0, 8).map(value => {
            if (typeof value !== "object" || value === null) return "unstructured interval";
            const detection = value as Record<string, unknown>;
            const channel = typeof detection.channel_id === "string" ? detection.channel_id : "channel unknown";
            const start = typeof detection.start === "number" ? detection.start : "?";
            const end = typeof detection.end === "number" ? detection.end : "?";
            const severity = typeof detection.severity === "string" ? `, ${detection.severity}` : "";
            return `${channel} [${start}, ${end}]${severity}`;
        });
        const method = typeof output.detector_method === "string" ? output.detector_method : "detector";
        return `${method}: ${detections.length} interval(s)${intervals.length ? ` — ${intervals.join("; ")}` : ""}`;
    }

    const health = output.health;
    if (typeof health === "object" && health !== null) {
        const report = health as Record<string, unknown>;
        const overall = typeof report.overall_status === "string" ? report.overall_status : "UNKNOWN";
        const subsystems =
            typeof report.subsystems === "object" && report.subsystems !== null
                ? Object.entries(report.subsystems as Record<string, unknown>).flatMap(([name, value]) => {
                      if (typeof value !== "object" || value === null) return [];
                      const status = (value as Record<string, unknown>).status;
                      return typeof status === "string" ? [`${name} ${status}`] : [];
                  })
                : [];
        return `Health assessment: ${overall} overall${subsystems.length ? ` — ${subsystems.join("; ")}` : ""}`;
    }

    const summary = Object.entries(output)
        .filter(([, value]) => ["string", "number", "boolean"].includes(typeof value))
        .map(([key, value]) => `${key.replaceAll("_", " ")}: ${String(value)}`);
    return summary.join(" · ") || "Structured model output returned; consult cited references.";
}

function FactList({ title, icon: Icon, values }: { title: string; icon: typeof Database; values: string[] }) {
    if (!values.length) return null;
    return (
        <section>
            <h3 className="mb-2 flex items-center gap-2 font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                <Icon className="size-3.5" aria-hidden /> {title}
            </h3>
            <ul className="flex flex-col gap-1.5">
                {values.map((value, index) => (
                    <li
                        key={`${title}-${index}`}
                        className="rounded-md border border-border/70 px-3 py-2 text-xs leading-relaxed"
                    >
                        {value}
                    </li>
                ))}
            </ul>
        </section>
    );
}
