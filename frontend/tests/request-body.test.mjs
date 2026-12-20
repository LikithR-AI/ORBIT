import assert from "node:assert/strict";
import { test } from "node:test";

import {
    BodySizeLimitError,
    InvalidContentLengthError,
    MAX_API_REQUEST_BODY_BYTES,
    readLimitedRequestBody,
} from "../lib/api/read-limited-body.ts";

function makeRequest(chunks, contentLength, closeStream = true) {
    let cancelled = false;
    const headers = new Headers();
    if (contentLength !== undefined) headers.set("content-length", contentLength);
    const body = chunks === null
        ? null
        : new ReadableStream({
              start(controller) {
                  for (const chunk of chunks) controller.enqueue(chunk);
                  if (closeStream) controller.close();
              },
              cancel() {
                  cancelled = true;
              },
          });
    return {
        request: { headers, body },
        wasCancelled: () => cancelled,
    };
}

const bytes = (length, value = 97) => new Uint8Array(length).fill(value);

test("accepts valid bodies below and exactly at the byte limit", async () => {
    const below = makeRequest([new TextEncoder().encode("abc")], "3");
    assert.equal(new TextDecoder().decode(await readLimitedRequestBody(below.request)), "abc");

    const withoutLength = makeRequest([new TextEncoder().encode("valid")]);
    assert.equal(new TextDecoder().decode(await readLimitedRequestBody(withoutLength.request)), "valid");

    const exact = makeRequest([bytes(MAX_API_REQUEST_BODY_BYTES)], String(MAX_API_REQUEST_BODY_BYTES));
    assert.equal((await readLimitedRequestBody(exact.request)).byteLength, MAX_API_REQUEST_BODY_BYTES);
});

test("enforces the actual byte limit when Content-Length is absent", async () => {
    const oversized = makeRequest([bytes(MAX_API_REQUEST_BODY_BYTES + 1)], undefined, false);
    await assert.rejects(readLimitedRequestBody(oversized.request), BodySizeLimitError);
    assert.equal(oversized.wasCancelled(), true);
});

test("enforces actual bytes when Content-Length understates the body", async () => {
    const understated = makeRequest([bytes(MAX_API_REQUEST_BODY_BYTES + 1)], "1", false);
    await assert.rejects(readLimitedRequestBody(understated.request), BodySizeLimitError);
    assert.equal(understated.wasCancelled(), true);
});

test("rejects declared oversized bodies before reading them", async () => {
    const declaredTooLarge = makeRequest([bytes(0)], String(MAX_API_REQUEST_BODY_BYTES + 1));
    await assert.rejects(readLimitedRequestBody(declaredTooLarge.request), BodySizeLimitError);
    assert.equal(declaredTooLarge.wasCancelled(), true);
});

test("rejects malformed or unsafe Content-Length values", async () => {
    for (const contentLength of ["-1", "1.5", "NaN", "9007199254740992"]) {
        const invalid = makeRequest([], contentLength);
        await assert.rejects(readLimitedRequestBody(invalid.request), InvalidContentLengthError);
    }
});

test("accepts a missing or explicitly empty request body", async () => {
    const absent = makeRequest(null);
    assert.equal((await readLimitedRequestBody(absent.request)).byteLength, 0);

    const empty = makeRequest([], "0");
    assert.equal((await readLimitedRequestBody(empty.request)).byteLength, 0);
});
