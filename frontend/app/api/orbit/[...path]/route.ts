import type { NextRequest } from "next/server";
import {
    BodySizeLimitError,
    InvalidContentLengthError,
    readLimitedRequestBody,
} from "@/lib/api/read-limited-body";

/**
 * Same-origin pass-through to the existing Python ORBIT REST API.
 * It forwards explicitly allowed read and query operations only and never generates data.
 * ORBIT_API_URL may override the local development default.
 */
const SEGMENT = /^[A-Za-z0-9._~-]+$/;

function apiBase(): string | null {
    const configured = process.env.ORBIT_API_URL?.trim();
    if (!configured && process.env.NODE_ENV === "production") return null;
    return (configured || "http://127.0.0.1:8000").replace(/\/+$/, "");
}

function notConfiguredResponse() {
    return Response.json({ error: "not_configured" }, { status: 503 });
}

export async function GET(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
    const normalizedBase = apiBase();
    if (!normalizedBase) return notConfiguredResponse();
    const serviceRoot = normalizedBase.endsWith("/api/v1")
        ? normalizedBase.slice(0, -"/api/v1".length)
        : normalizedBase;
    const base = `${serviceRoot}/api/v1`;

    const { path } = await params;
    if (!path.every(s => SEGMENT.test(s) && s !== "." && s !== "..")) {
        return Response.json({ error: "invalid_path" }, { status: 400 });
    }

    const targetPath =
        path.length === 1 && path[0] === "health" ? `${serviceRoot}/health` : `${base}/${path.join("/")}`;
    const target = new URL(targetPath);
    req.nextUrl.searchParams.forEach((v, k) => target.searchParams.append(k, v));

    try {
        const headers: Record<string, string> = { Accept: "application/json" };
        const authorization = req.headers.get("authorization");
        if (authorization) headers.Authorization = authorization;
        const upstream = await fetch(target, {
            headers,
            cache: "no-store",
            signal: AbortSignal.timeout(15_000),
        });
        return new Response(await upstream.text(), {
            status: upstream.status,
            headers: { "Content-Type": upstream.headers.get("Content-Type") ?? "application/json" },
        });
    } catch {
        return Response.json({ error: "unreachable" }, { status: 502 });
    }
}

export async function POST(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
    const normalizedBase = apiBase();
    if (!normalizedBase) return notConfiguredResponse();
    const base = normalizedBase.endsWith("/api/v1") ? normalizedBase : `${normalizedBase}/api/v1`;
    const { path } = await params;
    const joinedPath = path.join("/");
    if (!path.every(s => SEGMENT.test(s) && s !== "." && s !== "..")) {
        return Response.json({ error: "invalid_path" }, { status: 400 });
    }
    if (
        joinedPath !== "assistant/query" &&
        joinedPath !== "analysis/run" &&
        joinedPath !== "spacecraft" &&
        joinedPath !== "auth/register" &&
        joinedPath !== "auth/login" &&
        joinedPath !== "auth/logout"
    ) {
        return Response.json({ error: "method_not_allowed" }, { status: 405 });
    }
    if (!req.headers.get("content-type")?.toLowerCase().includes("application/json")) {
        return Response.json({ error: "content_type_must_be_json" }, { status: 415 });
    }
    let body: string;
    try {
        const bytes = await readLimitedRequestBody(req);
        body = new TextDecoder().decode(bytes);
    } catch (error) {
        if (error instanceof BodySizeLimitError) {
            return Response.json({ error: "body_too_large" }, { status: 413 });
        }
        if (error instanceof InvalidContentLengthError) {
            return Response.json({ error: "invalid_content_length" }, { status: 400 });
        }
        return Response.json({ error: "invalid_request_body" }, { status: 400 });
    }
    const target = new URL(`${base}/${joinedPath}`);
    try {
        const headers: Record<string, string> = { Accept: "application/json", "Content-Type": "application/json" };
        const authorization = req.headers.get("authorization");
        if (authorization) headers.Authorization = authorization;
        const upstream = await fetch(target, {
            method: "POST",
            headers,
            body,
            cache: "no-store",
            signal: AbortSignal.timeout(15_000),
        });
        return new Response(await upstream.text(), {
            status: upstream.status,
            headers: { "Content-Type": upstream.headers.get("Content-Type") ?? "application/json" },
        });
    } catch {
        return Response.json({ error: "unreachable" }, { status: 502 });
    }
}
