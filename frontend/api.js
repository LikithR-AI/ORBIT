/** Centralized API client for ORBIT Synthetic-Data MVP */

export class OrbitApiClient {
  constructor(baseUrl = "http://127.0.0.1:8000") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  setBaseUrl(url) {
    this.baseUrl = url.replace(/\/+$/, "");
  }

  async _request(path, options = {}) {
    let resp;
    try {
      resp = await fetch(`${this.baseUrl}${path}`, {
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options,
      });
    } catch (err) {
      throw new Error(`Backend unavailable at ${this.baseUrl}: ${err.message}`);
    }
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      const msg = data?.error?.message || `HTTP ${resp.status}`;
      throw new Error(msg);
    }
    return data;
  }

  getHealth() { return this._request("/health"); }
  getApiInfo() { return this._request("/api/v1"); }
  getSpacecraft() { return this._request("/api/v1/spacecraft"); }
  runAnalysis(payload) {
    return this._request("/api/v1/analysis/run", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }
  getAnalysis(runId) { return this._request(`/api/v1/analysis/${encodeURIComponent(runId)}`); }
  getChannelTelemetry(runId, channelId) {
    return this._request(
      `/api/v1/analysis/${encodeURIComponent(runId)}/telemetry/${encodeURIComponent(channelId)}`
    );
  }
}
