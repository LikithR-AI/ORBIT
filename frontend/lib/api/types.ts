export type Provenance = "synthetic" | "simulated" | "illustrative" | "verified" | "operator_supplied" | "unknown";

export interface OrbitalElements {
    altitudeKm: number;
    inclinationDeg: number;
    raanDeg: number;
    phaseDeg: number;
}

export interface Spacecraft {
    id: string;
    name: string;
    mission: string | null;
    description: string | null;
    provenance: Provenance;
    /** Orbital elements supplied by the API, if any, with their own provenance. */
    orbit: (OrbitalElements & { provenance: Provenance }) | null;
    operator: string | null;
    spacecraftType: string | null;
    analysisAvailable: boolean;
}

export interface Channel {
    id: string;
    name: string;
    subsystem: string | null;
    unit: string | null;
    description: string | null;
    samplingRateHz: number | null;
    samplingIntervalS: number | null;
    sampleCount: number | null;
}

export interface TelemetrySample {
    index: number;
    timestamp: string | null;
    original: number | null;
    normalized: number | null;
}

export interface AnomalyInterval {
    startIndex: number;
    endIndex: number;
    detector: string | null;
    label: string | null;
}

export interface TelemetrySeries {
    channelId: string;
    unit: string | null;
    samples: TelemetrySample[];
    normalization: { method: string; parameters: Record<string, string | number> } | null;
    anomalyIntervals: AnomalyInterval[];
    provenance: Provenance;
}

export interface Evidence {
    description: string;
    channel: string | null;
    detector: string | null;
    startIndex: number | null;
    endIndex: number | null;
}

export interface Incident {
    id: string;
    title: string | null;
    severity: string;
    startIndex: number;
    endIndex: number;
    channels: string[];
    subsystems: string[];
    correlationReasons: string[];
    evidence: Evidence[];
}

export const HEALTH_STATES = ["HEALTHY", "DEGRADED", "CRITICAL", "UNKNOWN"] as const;
export type HealthState = (typeof HEALTH_STATES)[number];

export const SUBSYSTEMS = ["EPS", "TCS", "ADCS", "COMMS"] as const;
export type Subsystem = (typeof SUBSYSTEMS)[number];

export interface StatusWithReasons {
    status: HealthState;
    reasons: string[];
    /** True when the API did not report this item at all. */
    missing: boolean;
}

export interface HealthReport {
    overall: StatusWithReasons;
    subsystems: Record<Subsystem, StatusWithReasons>;
    evaluatedAt: string | null;
}

export interface ReasoningPattern {
    name: string;
    description: string | null;
    evidenceStrength: string | null;
    channels: string[];
}

export interface ChannelPattern {
    channel: string;
    pattern: string;
    description: string | null;
}

export interface Detection {
    detector: string;
    channel: string | null;
    startIndex: number | null;
    endIndex: number | null;
    description: string | null;
}

export interface Investigation {
    title: string;
    rationale: string | null;
    subsystem: string | null;
}

export interface ReasoningResult {
    engine: { name: string | null; type: string | null; version: string | null };
    patterns: ReasoningPattern[];
    channelPatterns: ChannelPattern[];
    supportingDetections: Detection[];
    evidenceStrength: string | null;
    limitations: string[];
    suggestedInvestigations: Investigation[];
}

export interface Report {
    id: string;
    title: string;
    createdAt: string | null;
    summary: string | null;
    format: string | null;
    url: string | null;
    content: string | null;
}

export interface ApiStatus {
    reachable: boolean;
    service: string | null;
    version: string | null;
}

export interface FleetMemberSummary {
    spacecraftId: string;
    name: string;
    profileLabel: string;
    overallHealth: HealthState;
    subsystemHealth: Record<string, HealthState>;
    detectionCount: number;
    incidentCount: number;
    /** Null when a metadata-only satellite has no analysis run yet. */
    runId: string | null;
}

export interface FleetSummary {
    isSynthetic: boolean;
    spacecraftCount: number;
    fleetHealth: HealthState;
    members: FleetMemberSummary[];
    subsystemComparisonCounts: Record<string, Record<string, number>>;
    highestDetectionBurdenSpacecraft: string | null;
    detectionBurdenDefinition: string;
    crossSpacecraftCausality: string;
}

export interface AssistantToolCall {
    name: string;
    status: string;
    reference: string | null;
}

export interface AssistantReference {
    type: string;
    id: string;
    [key: string]: string;
}

export interface AssistantResponse {
    query: string;
    answer: string;
    provider: string;
    isSynthetic: boolean;
    observedFacts: string[];
    retrievedFacts: Record<string, unknown>[];
    modelOutputs: Record<string, unknown>[];
    hypotheses: string[];
    unknowns: string[];
    recommendations: string[];
    references: AssistantReference[];
    toolCalls: AssistantToolCall[];
    disclaimer: string;
}
