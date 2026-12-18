/** Pure SVG visualizations driven strictly by ORBIT API responses. */

const STATUS_COLOR = {
    HEALTHY: "#2ea043",
    DEGRADED: "#d29922",
    CRITICAL: "#f85149",
    UNKNOWN: "#6e7681",
};

export function renderDigitalTwinSvg(subsystems, selectedSub) {
    const nodes = [
        { id: "EPS", x: 60, y: 50, label: "EPS (Power)" },
        { id: "TCS", x: 240, y: 50, label: "TCS (Thermal)" },
        { id: "ADCS", x: 60, y: 150, label: "ADCS (Attitude)" },
        { id: "COMMS", x: 240, y: 150, label: "COMMS (RF)" },
    ];
    const rects = nodes
        .map(n => {
            const status = subsystems?.[n.id]?.status || "UNKNOWN";
            const color = STATUS_COLOR[status] || STATUS_COLOR.UNKNOWN;
            const strokeW = selectedSub === n.id ? 3 : 1.5;
            return `
        <g class="twin-node" data-subsystem="${n.id}" style="cursor:pointer">
          <rect x="${n.x}" y="${n.y}" width="140" height="58" rx="6"
                fill="rgba(255,255,255,0.04)" stroke="${color}" stroke-width="${strokeW}" />
          <text x="${n.x + 70}" y="${n.y + 24}" text-anchor="middle" fill="currentColor" font-size="12" font-weight="700">${n.label}</text>
          <text x="${n.x + 70}" y="${n.y + 44}" text-anchor="middle" fill="${color}" font-size="11" font-weight="700">${status}</text>
        </g>`;
        })
        .join("");

    return `
    <svg class="chart" viewBox="0 0 440 240" role="img" aria-label="Illustrative Spacecraft Digital-Twin Schematic">
      <line x1="200" y1="79" x2="240" y2="79" stroke="#6e7681" stroke-dasharray="4 3" />
      <line x1="130" y1="108" x2="130" y2="150" stroke="#6e7681" stroke-dasharray="4 3" />
      <line x1="310" y1="108" x2="310" y2="150" stroke="#6e7681" stroke-dasharray="4 3" />
      <line x1="200" y1="179" x2="240" y2="179" stroke="#6e7681" stroke-dasharray="4 3" />
      ${rects}
      <text x="220" y="228" text-anchor="middle" fill="#91869e" font-size="10">
        Illustrative Digital-Twin Schematic — Not Physical Flight Geometry
      </text>
    </svg>`;
}

export function renderTelemetryChartSvg(values, detections = []) {
    if (!values || values.length === 0) {
        return `<p class="muted">No telemetry samples available.</p>`;
    }
    const w = 680;
    const h = 210;
    const pad = 28;
    const minV = Math.min(...values);
    const maxV = Math.max(...values);
    const span = maxV - minV || 1;
    const n = values.length;

    const xOf = idx1 => pad + ((idx1 - 1) / Math.max(1, n - 1)) * (w - 2 * pad);
    const yOf = v => h - pad - ((v - minV) / span) * (h - 2 * pad);

    const anomalyBands = detections
        .map(d => {
            const x1 = xOf(d.start);
            const x2 = xOf(d.end);
            return `<rect x="${x1}" y="${pad}" width="${Math.max(2, x2 - x1)}" height="${h - 2 * pad}" fill="rgba(248,81,73,0.22)" />`;
        })
        .join("");

    const points = values.map((v, i) => `${xOf(i + 1).toFixed(1)},${yOf(v).toFixed(1)}`).join(" ");

    return `
    <svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="Telemetry Time Series">
      ${anomalyBands}
      <polyline fill="none" stroke="#b59ad9" stroke-width="1.6" points="${points}" />
      <text x="${pad}" y="16" fill="#91869e" font-size="10">max: ${maxV.toFixed(3)}</text>
      <text x="${pad}" y="${h - 8}" fill="#91869e" font-size="10">min: ${minV.toFixed(3)} | samples: 1..${n}</text>
    </svg>`;
}

export function renderIncidentTimelineSvg(incidents, maxLen = 200) {
    if (!incidents || incidents.length === 0) {
        return `<p class="muted">No incidents to display on timeline.</p>`;
    }
    const w = 680;
    const rowH = 26;
    const h = 30 + incidents.length * rowH;
    const pad = 110;
    const bars = incidents
        .map((inc, idx) => {
            const x1 = pad + ((inc.start - 1) / Math.max(1, maxLen - 1)) * (w - pad - 20);
            const x2 = pad + ((inc.end - 1) / Math.max(1, maxLen - 1)) * (w - pad - 20);
            const y = 18 + idx * rowH;
            const color = inc.severity === "critical" ? "#f85149" : "#d29922";
            return `
        <text x="8" y="${y + 13}" fill="currentColor" font-size="10">${inc.incident_id}</text>
        <rect x="${x1}" y="${y}" width="${Math.max(4, x2 - x1)}" height="16" rx="3" fill="${color}" />
        <text x="${x2 + 6}" y="${y + 12}" fill="#91869e" font-size="10">[${inc.start}, ${inc.end}]</text>`;
        })
        .join("");
    return `<svg class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="Incident Timeline">${bars}</svg>`;
}
