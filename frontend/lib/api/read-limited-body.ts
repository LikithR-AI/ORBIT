export const MAX_API_REQUEST_BODY_BYTES = 8192;

export class BodySizeLimitError extends Error {
    constructor(maxBytes: number) {
        super(`Request body exceeds ${maxBytes} bytes.`);
        this.name = "BodySizeLimitError";
    }
}

export class InvalidContentLengthError extends Error {
    constructor() {
        super("Content-Length must be a non-negative safe integer.");
        this.name = "InvalidContentLengthError";
    }
}

type BodyRequest = Pick<Request, "headers" | "body">;

/** Read at most maxBytes from a request stream, canceling as soon as it overflows. */
export async function readLimitedRequestBody(
    request: BodyRequest,
    maxBytes = MAX_API_REQUEST_BODY_BYTES,
): Promise<Uint8Array> {
    if (!Number.isSafeInteger(maxBytes) || maxBytes < 0) {
        throw new RangeError("maxBytes must be a non-negative safe integer.");
    }

    const contentLength = request.headers.get("content-length");
    if (contentLength !== null) {
        if (!/^\d+$/.test(contentLength)) {
            cancelUnconsumedBody(request.body);
            throw new InvalidContentLengthError();
        }
        const declaredBytes = Number(contentLength);
        if (!Number.isSafeInteger(declaredBytes)) {
            cancelUnconsumedBody(request.body);
            throw new InvalidContentLengthError();
        }
        if (declaredBytes > maxBytes) {
            cancelUnconsumedBody(request.body);
            throw new BodySizeLimitError(maxBytes);
        }
    }

    if (!request.body) return new Uint8Array();

    const reader = request.body.getReader();
    const chunks: Uint8Array[] = [];
    let totalBytes = 0;
    let released = false;
    const releaseLock = () => {
        if (!released) {
            reader.releaseLock();
            released = true;
        }
    };

    try {
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            const nextTotal = totalBytes + value.byteLength;
            if (nextTotal > maxBytes) {
                void reader.cancel().catch(() => undefined);
                releaseLock();
                throw new BodySizeLimitError(maxBytes);
            }
            chunks.push(value);
            totalBytes = nextTotal;
        }
    } finally {
        releaseLock();
    }

    const result = new Uint8Array(totalBytes);
    let offset = 0;
    for (const chunk of chunks) {
        result.set(chunk, offset);
        offset += chunk.byteLength;
    }
    return result;
}

function cancelUnconsumedBody(body: ReadableStream<Uint8Array> | null): void {
    if (body && !body.locked) void body.cancel().catch(() => undefined);
}
