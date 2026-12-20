/**
 * Single source of truth for the ORBIT REST API contract consumed by frontend-v2.
 * Paths are relative to ORBIT_API_URL and are requested through the
 * same-origin pass-through at /api/orbit/* (no data is generated there).
 * Adjust these paths if the Python service exposes different routes.
 */
const sc = (id: string) => `/spacecraft/${encodeURIComponent(id)}`;

export const endpoints = {
    status: () => "/health",
    fleet: () => "/spacecraft",
    fleetSummary: () => "/fleet/summary",
    assistantQuery: () => "/assistant/query",
    channels: (id: string) => `${sc(id)}/channels`,
    telemetry: (id: string, channel: string) => `${sc(id)}/channels/${encodeURIComponent(channel)}/telemetry`,
    incidents: (id: string) => `${sc(id)}/incidents`,
    health: (id: string) => `${sc(id)}/health`,
    reasoning: (id: string) => `${sc(id)}/reasoning`,
    reports: (id: string) => `${sc(id)}/reports`,
} as const;

export const PROXY_PREFIX = "/api/orbit";
