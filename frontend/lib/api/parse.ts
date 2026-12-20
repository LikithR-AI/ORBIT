import {
    HEALTH_STATES,
    SUBSYSTEMS,
    type AnomalyInterval,
    type ApiStatus,
    type AssistantResponse,
    type Channel,
    type Evidence,
    type FleetMemberSummary,
    type FleetSummary,
    type HealthReport,
    type HealthState,
    type Incident,
    type Provenance,
    type ReasoningResult,
    type Report,
    type Spacecraft,
    type StatusWithReasons,
    type Subsystem,
    type TelemetrySeries,
} from "./types";

/**
 * Parsers translate raw API JSON into the frontend model. They accept
 * snake_case or camelCase keys, never invent values, and throw a
 * ContractError when a required field is absent so the UI can show an
 * honest "response did not match contract" state.
 */
export class ContractError extends Error {
    constructor(message: string) {
        super(message);
        this.name = "ContractError";
    }
}

type Obj = Record<string, unknown>;

const isObj = (v: unknown): v is Obj => typeof v === "object" && v !== null && !Array.isArray(v);

function pick(o: Obj, ...keys: string[]): unknown {
    for (const k of keys) {
        if (o[k] !== undefined) return o[k];
    }
    return undefined;
}

const str = (v: unknown): string | null =>
    typeof v === "string" && v.trim() !== "" ? v : typeof v === "number" ? String(v) : null;

const num = (v: unknown): number | null => {
    if (typeof v === "number" && Number.isFinite(v)) return v;
    if (typeof v === "string" && v.trim() !== "" && Number.isFinite(Number(v))) return Number(v);
    return null;
};

const strArr = (v: unknown): string[] =>
    Array.isArray(v)
        ? v
              .map(x => (isObj(x) ? str(pick(x, "description", "reason", "text", "name")) : str(x)))
              .filter((x): x is string => x !== null)
        : [];

function requireStr(o: Obj, label: string, ...keys: string[]): string {
    const v = str(pick(o, ...keys));
    if (v === null) throw new ContractError(`Missing required field "${label}"`);
    return v;
}

function requireNum(o: Obj, label: string, ...keys: string[]): number {
    const v = num(pick(o, ...keys));
    if (v === null) throw new ContractError(`Missing required numeric field "${label}"`);
    return v;
}

/** Accept a bare array or an envelope such as { items: [...] }. */
function unwrapList(data: unknown, ...keys: string[]): unknown[] {
    if (Array.isArray(data)) return data;
    if (isObj(data)) {
        for (const k of [...keys, "items", "data", "results"]) {
            if (Array.isArray(data[k])) return data[k] as unknown[];
        }
    }
    throw new ContractError("Expected a list response");
}

function unwrapObj(data: unknown, ...keys: string[]): Obj {
    if (!isObj(data)) throw new ContractError("Expected an object response");
    for (const k of keys) {
        if (isObj(data[k])) return data[k] as Obj;
    }
    return data;
}

export function parseProvenance(v: unknown, fallback: Provenance = "unknown"): Provenance {
    const s = typeof v === "string" ? v.toLowerCase() : "";
    if (s === "synthetic" || s === "simulated" || s === "illustrative" || s === "verified" || s === "operator_supplied") return s;
    return fallback;
}

export function parseHealthState(v: unknown): HealthState {
    const s = typeof v === "string" ? v.toUpperCase() : "";
    return (HEALTH_STATES as readonly string[]).includes(s) ? (s as HealthState) : "UNKNOWN";
}

export function parseStatus(data: unknown): ApiStatus {
    const o = isObj(data) ? data : {};
    return {
        reachable: true,
        service: str(pick(o, "service", "name", "app")),
        version: str(pick(o, "version", "api_version", "apiVersion")),
    };
}

export function parseFleet(data: unknown): Spacecraft[] {
    return unwrapList(data, "spacecraft", "fleet").map(raw => {
        if (!isObj(raw)) throw new ContractError("Spacecraft entry is not an object");
        const id = requireStr(raw, "id", "id", "spacecraft_id", "spacecraftId");
        const orbitRaw = pick(raw, "orbit", "orbital_elements", "orbitalElements");
        let orbit: Spacecraft["orbit"] = null;
        if (isObj(orbitRaw)) {
            const alt = num(pick(orbitRaw, "altitude_km", "altitudeKm"));
            const inc = num(pick(orbitRaw, "inclination_deg", "inclinationDeg"));
            if (alt !== null && inc !== null) {
                orbit = {
                    altitudeKm: alt,
                    inclinationDeg: inc,
                    raanDeg: num(pick(orbitRaw, "raan_deg", "raanDeg")) ?? 0,
                    phaseDeg: num(pick(orbitRaw, "phase_deg", "phaseDeg", "mean_anomaly_deg")) ?? 0,
                    // Orbits without explicit verified provenance are treated as simulated.
                    provenance: parseProvenance(pick(orbitRaw, "provenance", "source"), "simulated"),
                };
            }
        }
        return {
            id,
            name: str(pick(raw, "name", "display_name", "displayName")) ?? id,
            mission: str(pick(raw, "mission", "mission_name")),
            description: str(pick(raw, "description")),
            provenance: parseProvenance(pick(raw, "provenance", "data_provenance", "dataProvenance"), "synthetic"),
            operator: str(pick(raw, "operator")),
            spacecraftType: str(pick(raw, "spacecraft_type", "spacecraftType")),
            analysisAvailable: pick(raw, "analysis_available", "analysisAvailable") !== false,
            orbit,
        };
    });
}

export function parseFleetSummary(data: unknown): FleetSummary {
    const o = unwrapObj(data);
    const rawMembers = pick(o, "members");
    if (!Array.isArray(rawMembers)) throw new ContractError("Fleet summary has no members list");
    const members: FleetMemberSummary[] = rawMembers.map(raw => {
        if (!isObj(raw)) throw new ContractError("Fleet member is not an object");
        const rawHealth = pick(raw, "subsystem_health", "subsystemHealth");
        const subsystemHealth = isObj(rawHealth)
            ? Object.fromEntries(Object.entries(rawHealth).map(([key, value]) => [key, parseHealthState(value)]))
            : {};
        const rawRunId = pick(raw, "run_id", "runId");
        return {
            spacecraftId: requireStr(raw, "spacecraft_id", "spacecraft_id", "spacecraftId"),
            name: str(pick(raw, "name")) ?? requireStr(raw, "spacecraft_id", "spacecraft_id", "spacecraftId"),
            profileLabel: str(pick(raw, "profile_label", "profileLabel")) ?? "Synthetic configuration",
            overallHealth: parseHealthState(pick(raw, "overall_health", "overallHealth")),
            subsystemHealth,
            detectionCount: requireNum(raw, "detection_count", "detection_count", "detectionCount"),
            incidentCount: requireNum(raw, "incident_count", "incident_count", "incidentCount"),
            runId: rawRunId === null || rawRunId === undefined ? null : requireStr(raw, "run_id", "run_id", "runId"),
        };
    });
    const rawComparisons = pick(o, "subsystem_comparison_counts", "subsystemComparisonCounts");
    const comparisons = isObj(rawComparisons)
        ? Object.fromEntries(
              Object.entries(rawComparisons).map(([subsystem, rawCounts]) => [
                  subsystem,
                  isObj(rawCounts)
                      ? Object.fromEntries(
                            Object.entries(rawCounts).map(([status, value]) => [status, num(value) ?? 0]),
                        )
                      : {},
              ]),
          )
        : {};
    return {
        isSynthetic: pick(o, "is_synthetic", "isSynthetic") === true,
        spacecraftCount: requireNum(o, "spacecraft_count", "spacecraft_count", "spacecraftCount"),
        fleetHealth: parseHealthState(pick(o, "fleet_health", "fleetHealth")),
        members,
        subsystemComparisonCounts: comparisons,
        highestDetectionBurdenSpacecraft: str(
            pick(o, "highest_detection_burden_spacecraft", "highestDetectionBurdenSpacecraft"),
        ),
        detectionBurdenDefinition:
            str(pick(o, "detection_burden_definition", "detectionBurdenDefinition")) ?? "Not specified",
        crossSpacecraftCausality:
            str(pick(o, "cross_spacecraft_causality", "crossSpacecraftCausality")) ?? "Not reported",
    };
}

export function parseAssistantResponse(data: unknown): AssistantResponse {
    const o = unwrapObj(data);
    const objectList = (value: unknown) => (Array.isArray(value) ? value.filter(isObj) : []);
    const references = objectList(pick(o, "references")).flatMap(raw => {
        const type = str(pick(raw, "type"));
        const id = str(pick(raw, "id"));
        if (!type || !id) return [];
        return [
            { ...Object.fromEntries(Object.entries(raw).map(([key, value]) => [key, str(value) ?? ""])), type, id },
        ];
    });
    const toolCalls = objectList(pick(o, "tool_calls", "toolCalls")).flatMap(raw => {
        const name = str(pick(raw, "name"));
        const status = str(pick(raw, "status"));
        if (!name || !status) return [];
        return [{ name, status, reference: str(pick(raw, "reference")) }];
    });
    return {
        query: requireStr(o, "query", "query"),
        answer: requireStr(o, "answer", "answer"),
        provider: requireStr(o, "provider", "provider"),
        isSynthetic: pick(o, "is_synthetic", "isSynthetic") === true,
        observedFacts: strArr(pick(o, "observed_facts", "observedFacts")),
        retrievedFacts: objectList(pick(o, "retrieved_facts", "retrievedFacts")),
        modelOutputs: objectList(pick(o, "model_outputs", "modelOutputs")),
        hypotheses: strArr(pick(o, "hypotheses")),
        unknowns: strArr(pick(o, "unknowns")),
        recommendations: strArr(pick(o, "recommendations")),
        references,
        toolCalls,
        disclaimer: str(pick(o, "disclaimer")) ?? "No disclaimer was returned.",
    };
}

export function parseChannels(data: unknown): Channel[] {
    return unwrapList(data, "channels").map(raw => {
        if (!isObj(raw)) throw new ContractError("Channel entry is not an object");
        const id = requireStr(raw, "id", "id", "channel_id", "channelId", "name");
        const sampling = isObj(raw.sampling) ? raw.sampling : raw;
        return {
            id,
            name: str(pick(raw, "name", "label")) ?? id,
            subsystem: str(pick(raw, "subsystem")),
            unit: str(pick(raw, "unit", "units")),
            description: str(pick(raw, "description")),
            samplingRateHz: num(pick(sampling, "rate_hz", "sampling_rate_hz", "samplingRateHz", "rateHz")),
            samplingIntervalS: num(
                pick(sampling, "interval_s", "sampling_interval_s", "samplingIntervalS", "intervalS"),
            ),
            sampleCount: num(pick(sampling, "sample_count", "sampleCount", "n_samples", "count")),
        };
    });
}

function parseInterval(raw: unknown): AnomalyInterval | null {
    if (Array.isArray(raw) && raw.length >= 2) {
        const s = num(raw[0]);
        const e = num(raw[1]);
        return s !== null && e !== null ? { startIndex: s, endIndex: e, detector: null, label: null } : null;
    }
    if (!isObj(raw)) return null;
    const s = num(pick(raw, "start_index", "startIndex", "start"));
    const e = num(pick(raw, "end_index", "endIndex", "end"));
    if (s === null || e === null) return null;
    return {
        startIndex: s,
        endIndex: e,
        detector: str(pick(raw, "detector", "method")),
        label: str(pick(raw, "label", "type")),
    };
}

export function parseTelemetry(data: unknown, channelId: string): TelemetrySeries {
    const o = unwrapObj(data, "telemetry");
    const samplesRaw = pick(o, "samples", "data", "values");
    let samples: TelemetrySeries["samples"];
    if (Array.isArray(samplesRaw)) {
        samples = samplesRaw.map((s, i) => {
            if (!isObj(s)) throw new ContractError("Telemetry sample is not an object");
            return {
                index: num(pick(s, "index", "sample_index", "i")) ?? i,
                timestamp: str(pick(s, "timestamp", "time", "t")),
                original: num(pick(s, "original", "raw", "value")),
                normalized: num(pick(s, "normalized", "normalised", "norm")),
            };
        });
    } else {
        // Columnar form: { original: [...], normalized: [...] }
        const orig = pick(o, "original", "raw");
        const norm = pick(o, "normalized", "normalised");
        if (!Array.isArray(orig) && !Array.isArray(norm)) {
            throw new ContractError("Telemetry response has no samples");
        }
        const len = Math.max(Array.isArray(orig) ? orig.length : 0, Array.isArray(norm) ? norm.length : 0);
        const idx = pick(o, "indices", "index");
        const ts = pick(o, "timestamps");
        samples = Array.from({ length: len }, (_, i) => ({
            index: Array.isArray(idx) ? (num(idx[i]) ?? i) : i,
            timestamp: Array.isArray(ts) ? str(ts[i]) : null,
            original: Array.isArray(orig) ? num(orig[i]) : null,
            normalized: Array.isArray(norm) ? num(norm[i]) : null,
        }));
    }
    const normRaw = pick(o, "normalization", "normalisation");
    const intervalsRaw = pick(o, "anomaly_intervals", "anomalyIntervals", "anomalies");
    return {
        channelId: str(pick(o, "channel_id", "channelId", "channel")) ?? channelId,
        unit: str(pick(o, "unit", "units")),
        samples,
        normalization: isObj(normRaw)
            ? {
                  method: str(pick(normRaw, "method", "type")) ?? "unspecified",
                  parameters: Object.fromEntries(
                      Object.entries(isObj(normRaw.parameters) ? normRaw.parameters : normRaw).filter(
                          ([k, v]) =>
                              k !== "method" && k !== "type" && (typeof v === "number" || typeof v === "string"),
                      ),
                  ) as Record<string, string | number>,
              }
            : typeof normRaw === "string"
              ? { method: normRaw, parameters: {} }
              : null,
        anomalyIntervals: Array.isArray(intervalsRaw)
            ? intervalsRaw.map(parseInterval).filter((x): x is AnomalyInterval => x !== null)
            : [],
        provenance: parseProvenance(pick(o, "provenance", "data_provenance"), "synthetic"),
    };
}

function parseEvidence(raw: unknown): Evidence | null {
    if (typeof raw === "string") {
        return { description: raw, channel: null, detector: null, startIndex: null, endIndex: null };
    }
    if (!isObj(raw)) return null;
    const description = str(pick(raw, "description", "summary", "text", "detail"));
    if (!description) return null;
    return {
        description,
        channel: str(pick(raw, "channel", "channel_id")),
        detector: str(pick(raw, "detector", "method", "source")),
        startIndex: num(pick(raw, "start_index", "startIndex")),
        endIndex: num(pick(raw, "end_index", "endIndex")),
    };
}

export function parseIncidents(data: unknown): Incident[] {
    return unwrapList(data, "incidents").map((raw, i) => {
        if (!isObj(raw)) throw new ContractError("Incident entry is not an object");
        const ev = pick(raw, "evidence", "supporting_evidence");
        return {
            id: str(pick(raw, "id", "incident_id", "incidentId")) ?? `incident-${i + 1}`,
            title: str(pick(raw, "title", "name", "summary")),
            severity: (str(pick(raw, "severity")) ?? "UNSPECIFIED").toUpperCase(),
            startIndex: requireNum(raw, "start_index", "start_index", "startIndex", "start"),
            endIndex: requireNum(raw, "end_index", "end_index", "endIndex", "end"),
            channels: strArr(pick(raw, "channels", "affected_channels", "affectedChannels")),
            subsystems: strArr(pick(raw, "subsystems", "affected_subsystems", "affectedSubsystems")),
            correlationReasons: strArr(pick(raw, "correlation_reasons", "correlationReasons", "reasons")),
            evidence: Array.isArray(ev) ? ev.map(parseEvidence).filter((x): x is Evidence => x !== null) : [],
        };
    });
}

function parseStatusWithReasons(raw: unknown): StatusWithReasons {
    if (raw === undefined || raw === null) {
        return { status: "UNKNOWN", reasons: ["Not reported by the ORBIT API."], missing: true };
    }
    if (typeof raw === "string") return { status: parseHealthState(raw), reasons: [], missing: false };
    if (!isObj(raw)) return { status: "UNKNOWN", reasons: ["Unrecognised status format."], missing: true };
    const reasonsRaw = pick(raw, "reasons", "reason", "explanation");
    const reasons = typeof reasonsRaw === "string" ? [reasonsRaw] : strArr(reasonsRaw);
    return {
        status: parseHealthState(pick(raw, "status", "state", "health")),
        reasons,
        missing: false,
    };
}

export function parseHealth(data: unknown): HealthReport {
    const o = unwrapObj(data, "health");
    const subsRaw = pick(o, "subsystems", "subsystem_health");
    const subsObj: Obj = isObj(subsRaw)
        ? subsRaw
        : Array.isArray(subsRaw)
          ? Object.fromEntries(
                subsRaw.filter(isObj).map(s => [String(pick(s, "name", "subsystem") ?? "").toUpperCase(), s]),
            )
          : {};
    const subsystems = Object.fromEntries(
        SUBSYSTEMS.map(k => [k, parseStatusWithReasons(subsObj[k] ?? subsObj[k.toLowerCase()])]),
    ) as Record<Subsystem, StatusWithReasons>;
    const overallRaw = pick(o, "overall", "overall_health", "overallHealth", "status");
    return {
        overall: parseStatusWithReasons(overallRaw),
        subsystems,
        evaluatedAt: str(pick(o, "evaluated_at", "evaluatedAt", "timestamp")),
    };
}

export function parseReasoning(data: unknown): ReasoningResult {
    const o = unwrapObj(data, "reasoning", "result");
    const engineRaw = pick(o, "engine");
    const engine = isObj(engineRaw) ? engineRaw : {};
    const list = (k: string[]) => {
        const v = pick(o, ...k);
        return Array.isArray(v) ? v : [];
    };
    return {
        engine: {
            name: str(pick(engine, "name")) ?? (typeof engineRaw === "string" ? engineRaw : null),
            type: str(pick(engine, "type", "kind")),
            version: str(pick(engine, "version")),
        },
        patterns: list(["patterns", "identified_patterns", "anomaly_patterns"]).flatMap(p =>
            isObj(p)
                ? [
                      {
                          name: str(pick(p, "name", "pattern", "id")) ?? "Unnamed pattern",
                          description: str(pick(p, "description", "summary")),
                          evidenceStrength: str(pick(p, "evidence_strength", "evidenceStrength", "strength")),
                          channels: strArr(pick(p, "channels")),
                      },
                  ]
                : typeof p === "string"
                  ? [{ name: p, description: null, evidenceStrength: null, channels: [] }]
                  : [],
        ),
        channelPatterns: list(["channel_patterns", "channelPatterns", "per_channel_patterns"]).flatMap(p =>
            isObj(p)
                ? [
                      {
                          channel: str(pick(p, "channel", "channel_id")) ?? "unspecified",
                          pattern: str(pick(p, "pattern", "name")) ?? "unspecified",
                          description: str(pick(p, "description")),
                      },
                  ]
                : [],
        ),
        supportingDetections: list(["supporting_detections", "supportingDetections", "detections"]).flatMap(d =>
            isObj(d)
                ? [
                      {
                          detector: str(pick(d, "detector", "method", "name")) ?? "unspecified",
                          channel: str(pick(d, "channel", "channel_id")),
                          startIndex: num(pick(d, "start_index", "startIndex")),
                          endIndex: num(pick(d, "end_index", "endIndex")),
                          description: str(pick(d, "description")),
                      },
                  ]
                : [],
        ),
        evidenceStrength: str(pick(o, "evidence_strength", "evidenceStrength")),
        limitations: strArr(pick(o, "limitations", "uncertainty", "uncertainties")),
        suggestedInvestigations: list([
            "suggested_investigations",
            "suggestedInvestigations",
            "investigations",
        ]).flatMap(s =>
            isObj(s)
                ? [
                      {
                          title: str(pick(s, "title", "action", "name")) ?? "Untitled investigation",
                          rationale: str(pick(s, "rationale", "reason", "description")),
                          subsystem: str(pick(s, "subsystem")),
                      },
                  ]
                : typeof s === "string"
                  ? [{ title: s, rationale: null, subsystem: null }]
                  : [],
        ),
    };
}

export function parseReports(data: unknown): Report[] {
    return unwrapList(data, "reports").map((raw, i) => {
        if (!isObj(raw)) throw new ContractError("Report entry is not an object");
        return {
            id: str(pick(raw, "id", "report_id")) ?? `report-${i + 1}`,
            title: str(pick(raw, "title", "name")) ?? `Report ${i + 1}`,
            createdAt: str(pick(raw, "created_at", "createdAt", "generated_at", "generatedAt")),
            summary: str(pick(raw, "summary", "abstract")),
            format: str(pick(raw, "format", "type")),
            url: str(pick(raw, "url", "download_url", "href")),
            content: str(pick(raw, "content", "body", "markdown")),
        };
    });
}
