import { OrbitApiClient } from "./api.js";
import { renderDigitalTwinSvg, renderIncidentTimelineSvg, renderTelemetryChartSvg } from "./charts.js";

const client = new OrbitApiClient(document.getElementById("api-base-url").value);
const state = {
    spacecraftList: [],
    runs: [],
    currentRun: null,
    selectedSubsystem: "EPS",
    selectedChannel: null,
    selectedTelemetry: null,
    useNormalized: true,
    selectedIncidentId: null,
};

const badgeClass = status => `badge badge-${(status || "unknown").toLowerCase()}`;

function showError(msg) {
    const el = document.getElementById("error-banner");
    el.textContent = msg;
    el.classList.remove("hidden");
}

function clearError() {
    document.getElementById("error-banner").classList.add("hidden");
}

async function checkConnectivity() {
    const pill = document.getElementById("api-status-pill");
    try {
        await client.getHealth();
        const sc = await client.getSpacecraft();
        state.spacecraftList = sc.spacecraft || [];
        pill.textContent = "API ONLINE";
        pill.className = "badge badge-healthy";
        clearError();
    } catch (err) {
        pill.textContent = "API OFFLINE";
        pill.className = "badge badge-critical";
        showError(err.message);
    }
    renderAll();
}

async function loadTelemetryForChannel(channelId) {
    if (!state.currentRun || !channelId) return;
    state.selectedChannel = channelId;
    try {
        state.selectedTelemetry = await client.getChannelTelemetry(state.currentRun.run_id, channelId);
        clearError();
    } catch (err) {
        showError(err.message);
    }
    renderTelemetryTab();
}

function renderAll() {
    renderFleetTab();
    renderSpacecraftTab();
    renderTelemetryTab();
    renderIncidentsTab();
    renderHealthTab();
    renderReasoningTab();
}

function renderFleetTab() {
    const el = document.getElementById("tab-fleet");
    const run = state.currentRun;
    const subs = run?.subsystem_health?.subsystems || {};
    const counts = { HEALTHY: 0, DEGRADED: 0, CRITICAL: 0, UNKNOWN: 0 };
    Object.values(subs).forEach(s => {
        counts[s.status] = (counts[s.status] || 0) + 1;
    });

    el.innerHTML = `
    <div class="panel">
      <h2>Fleet Overview <span class="badge badge-info">SYNTHETIC MVP</span></h2>
      <p class="muted">Spacecraft available: ${state.spacecraftList.length} | Recent runs in session: ${state.runs.length}</p>
      <div class="grid-4">
        <div class="panel"><h3>HEALTHY</h3><strong>${counts.HEALTHY}</strong></div>
        <div class="panel"><h3>DEGRADED</h3><strong>${counts.DEGRADED}</strong></div>
        <div class="panel"><h3>CRITICAL</h3><strong>${counts.CRITICAL}</strong></div>
        <div class="panel"><h3>UNKNOWN</h3><strong>${counts.UNKNOWN}</strong></div>
      </div>
    </div>
    <div class="panel">
      <h2>Recent Analysis Runs</h2>
      ${
          state.runs.length === 0
              ? `<p class="muted">No runs yet. Submit an analysis from the sidebar.</p>`
              : `
      <table>
        <thead><tr><th>Run ID</th><th>Spacecraft</th><th>Overall Health</th><th>Incidents</th><th>Action</th></tr></thead>
        <tbody>
          ${state.runs
              .map(
                  r => `
            <tr>
              <td>${r.run_id}</td>
              <td>${r.provenance.spacecraft_id}</td>
              <td><span class="${badgeClass(r.subsystem_health.overall_status)}">${r.subsystem_health.overall_status}</span></td>
              <td>${r.incidents.length}</td>
              <td><button class="btn btn-secondary load-run-btn" data-run="${r.run_id}">Load</button></td>
            </tr>`,
              )
              .join("")}
        </tbody>
      </table>`
      }
    </div>`;

    el.querySelectorAll(".load-run-btn").forEach(btn => {
        btn.addEventListener("click", async () => {
            state.currentRun = await client.getAnalysis(btn.dataset.run);
            const firstCh = Object.keys(state.currentRun.telemetry_metadata.channels)[0];
            await loadTelemetryForChannel(firstCh);
            renderAll();
        });
    });
}

function renderSpacecraftTab() {
    const el = document.getElementById("tab-spacecraft");
    const run = state.currentRun;
    if (!run) {
        el.innerHTML = `<div class="panel"><p class="muted">Run an analysis to inspect spacecraft workspace and digital twin.</p></div>`;
        return;
    }
    const subs = run.subsystem_health.subsystems;
    const sel = subs[state.selectedSubsystem];
    el.innerHTML = `
    <div class="grid-2">
      <div class="panel">
        <h2>Digital-Twin Schematic (${run.provenance.spacecraft_id})</h2>
        ${renderDigitalTwinSvg(subs, state.selectedSubsystem)}
      </div>
      <div class="panel">
        <h2>Selected Subsystem: ${state.selectedSubsystem} <span class="${badgeClass(sel?.status)}">${sel?.status || "UNKNOWN"}</span></h2>
        <p>${sel?.explanation || "No subsystem data."}</p>
        <p class="muted">Channels: ${(sel?.contributing_channels || []).join(", ") || "None"}</p>
        <p class="muted">Incidents: ${(sel?.incident_ids || []).join(", ") || "None"}</p>
      </div>
    </div>`;

    el.querySelectorAll(".twin-node").forEach(node => {
        node.addEventListener("click", () => {
            state.selectedSubsystem = node.dataset.subsystem;
            renderSpacecraftTab();
        });
    });
}

function renderTelemetryTab() {
    const el = document.getElementById("tab-telemetry");
    const run = state.currentRun;
    if (!run) {
        el.innerHTML = `<div class="panel"><p class="muted">Run an analysis to inspect channel telemetry.</p></div>`;
        return;
    }
    const channels = Object.keys(run.telemetry_metadata.channels);
    const tel = state.selectedTelemetry;
    const values = tel ? (state.useNormalized ? tel.normalized_telemetry : tel.original_telemetry) : [];
    const dets = run.detection_summary.detections.filter(d => d.channel_id === state.selectedChannel);

    el.innerHTML = `
    <div class="panel">
      <h2>Telemetry Analysis (${run.run_id} | seed=${run.provenance.seed} | method=${run.detection_summary.method})</h2>
      <div class="topbar-controls" style="margin-bottom:0.75rem">
        <select id="tel-channel-select">
          ${channels.map(c => `<option value="${c}" ${c === state.selectedChannel ? "selected" : ""}>${c}</option>`).join("")}
        </select>
        <button id="tel-scale-toggle" class="btn btn-secondary" type="button">
          Showing: ${state.useNormalized ? "Normalized" : "Original"}
        </button>
        <span class="muted">Unit: ${tel?.unit || "N/A"} | dt=${tel?.sampling_interval_s || "-"}s</span>
      </div>
      ${renderTelemetryChartSvg(values, dets)}
    </div>`;

    el.querySelector("#tel-channel-select")?.addEventListener("change", e => loadTelemetryForChannel(e.target.value));
    el.querySelector("#tel-scale-toggle")?.addEventListener("click", () => {
        state.useNormalized = !state.useNormalized;
        renderTelemetryTab();
    });
}

function renderIncidentsTab() {
    const el = document.getElementById("tab-incidents");
    const run = state.currentRun;
    if (!run) {
        el.innerHTML = `<div class="panel"><p class="muted">Run an analysis to inspect incidents.</p></div>`;
        return;
    }
    const incs = run.incidents;
    el.innerHTML = `
    <div class="panel">
      <h2>Incident Timeline (1-based inclusive indices)</h2>
      ${renderIncidentTimelineSvg(incs)}
    </div>
    <div class="panel">
      <h2>Incidents (${incs.length})</h2>
      ${
          incs.length === 0
              ? `<p class="muted">No incidents detected.</p>`
              : `
      <table>
        <thead><tr><th>ID</th><th>Severity</th><th>Interval</th><th>Subsystems</th><th>Channels</th><th>Correlation</th></tr></thead>
        <tbody>
          ${incs
              .map(
                  inc => `
            <tr>
              <td>${inc.incident_id}</td>
              <td><span class="${badgeClass(inc.severity)}">${inc.severity}</span></td>
              <td>[${inc.start}, ${inc.end}]</td>
              <td>${inc.subsystems.join(", ")}</td>
              <td>${inc.channel_ids.join(", ")}</td>
              <td>${inc.correlation_reasons.join("; ")}</td>
            </tr>`,
              )
              .join("")}
        </tbody>
      </table>`
      }
    </div>`;
}

function renderHealthTab() {
    const el = document.getElementById("tab-health");
    const run = state.currentRun;
    if (!run) {
        el.innerHTML = `<div class="panel"><p class="muted">Run an analysis to inspect health status.</p></div>`;
        return;
    }
    const h = run.subsystem_health;
    el.innerHTML = `
    <div class="panel">
      <h2>Overall Health: <span class="${badgeClass(h.overall_status)}">${h.overall_status}</span></h2>
      <p class="muted">${h.assessment_note}</p>
      <div class="grid-2">
        ${Object.values(h.subsystems)
            .map(
                s => `
          <div class="panel">
            <h3>${s.subsystem} <span class="${badgeClass(s.status)}">${s.status}</span></h3>
            <p>${s.explanation}</p>
          </div>`,
            )
            .join("")}
      </div>
    </div>`;
}

function renderReasoningTab() {
    const el = document.getElementById("tab-reasoning");
    const run = state.currentRun;
    if (!run) {
        el.innerHTML = `<div class="panel"><p class="muted">Run an analysis to inspect rule-based reasoning.</p></div>`;
        return;
    }
    const r = run.reasoning;
    el.innerHTML = `
    <div class="panel">
      <h2>Deterministic Rule-Based Reasoning <span class="badge badge-info">NOT AN LLM</span></h2>
      <p>${r.overall_summary}</p>
      <p class="muted">${r.disclaimer}</p>
    </div>
    ${
        r.incident_explanations.length === 0
            ? `<div class="panel"><p class="muted">No incident explanations generated.</p></div>`
            : r.incident_explanations
                  .map(
                      exp => `
        <div class="panel">
          <h3>${exp.incident_id} — Evidence Strength: <span class="badge badge-info">${exp.evidence_strength}</span></h3>
          <p>${exp.summary}</p>
          <p><strong>Incident Patterns:</strong> ${exp.observed_patterns.join(", ")}</p>
          <p><strong>Per-Channel Patterns:</strong> ${Object.entries(exp.channel_patterns)
              .map(([k, v]) => `${k}: [${v.join(", ")}]`)
              .join(" | ")}</p>
          <p><strong>Recommended Investigations:</strong></p>
          <ul>${exp.recommended_investigations.map(i => `<li>${i}</li>`).join("")}</ul>
          <p class="muted"><strong>Uncertainty:</strong> ${exp.uncertainty_notes.join(" ")}</p>
        </div>`,
                  )
                  .join("")
    }`;
}

document.querySelectorAll(".nav-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
});

document.getElementById("theme-toggle").addEventListener("click", e => {
    document.documentElement.setAttribute("data-theme", "dark");
    e.target.textContent = "Dark UI";
});

document.getElementById("api-base-url").addEventListener("change", e => {
    client.setBaseUrl(e.target.value);
    checkConnectivity();
});

document.getElementById("analysis-form").addEventListener("submit", async e => {
    e.preventDefault();
    const feedback = document.getElementById("run-feedback");
    feedback.textContent = "Running synthetic analysis...";
    try {
        const res = await client.runAnalysis({
            spacecraft_id: document.getElementById("input-spacecraft").value,
            seed: Number(document.getElementById("input-seed").value),
            detector_method: document.getElementById("input-detector").value,
            enable_anomalies: document.getElementById("input-anomalies").checked,
        });
        state.currentRun = res;
        if (!state.runs.some(r => r.run_id === res.run_id)) {
            state.runs.unshift(res);
        }
        const firstCh = Object.keys(res.telemetry_metadata.channels)[0];
        await loadTelemetryForChannel(firstCh);
        clearError();
        feedback.textContent = `Completed: ${res.run_id}`;
        renderAll();
    } catch (err) {
        feedback.textContent = "";
        showError(err.message);
    }
});

checkConnectivity();
