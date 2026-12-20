"use client";

import useSWR, { type SWRConfiguration } from "swr";
import { OrbitApiError, orbitFetch } from "./client";
import { endpoints } from "./endpoints";
import {
    parseChannels,
    parseFleet,
    parseFleetSummary,
    parseHealth,
    parseIncidents,
    parseReasoning,
    parseReports,
    parseStatus,
    parseTelemetry,
} from "./parse";

const config: SWRConfiguration = {
    revalidateOnFocus: false,
    shouldRetryOnError: err =>
        !(err instanceof OrbitApiError && (err.kind === "not_configured" || err.kind === "not_found")),
    errorRetryCount: 2,
};

function useOrbit<T>(path: string | null, parse: (d: unknown) => T, extra?: SWRConfiguration) {
    return useSWR<T, OrbitApiError>(path, path ? () => orbitFetch(path, parse) : null, { ...config, ...extra });
}

export const useApiStatus = () => useOrbit(endpoints.status(), parseStatus, { refreshInterval: 30_000 });
export const useFleet = () => useOrbit(endpoints.fleet(), parseFleet);
export const useFleetSummary = () => useOrbit(endpoints.fleetSummary(), parseFleetSummary);
export const useChannels = (id: string | null) => useOrbit(id ? endpoints.channels(id) : null, parseChannels);
export const useTelemetry = (id: string | null, channel: string | null) =>
    useOrbit(id && channel ? endpoints.telemetry(id, channel) : null, d => parseTelemetry(d, channel ?? ""));
export const useIncidents = (id: string | null) => useOrbit(id ? endpoints.incidents(id) : null, parseIncidents);
export const useHealth = (id: string | null) => useOrbit(id ? endpoints.health(id) : null, parseHealth);
export const useReasoning = (id: string | null) => useOrbit(id ? endpoints.reasoning(id) : null, parseReasoning);
export const useReports = (id: string | null) => useOrbit(id ? endpoints.reports(id) : null, parseReports);
