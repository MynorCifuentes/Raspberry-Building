

const POLL_MS = 5000; // cada cuánto se refresca la telemetría vía REST

const SENSOR_META = {
  temperatura: { label: "Temperatura", unit: "°C" },
  humedad:     { label: "Humedad",     unit: "%"  },
  gas:         { label: "Gas / Humo",  unit: "ppm" },
};

const sparklines = {};
let mainChart = null;
let activeSensorTab = "temperatura";
let activeHistoryTab = "eventos";

// Tarjetas de sensores
function buildSensorCards() {
  const grid = document.getElementById("sensor-grid");
  grid.innerHTML = "";
  Object.entries(SENSOR_META).forEach(([key, meta]) => {
    const card = document.createElement("div");
    card.className = "sensor-card";
    card.innerHTML = `
      <div class="label">${meta.label}</div>
      <div class="value">
        <span id="val-${key}">--</span><span class="unit">${meta.unit}</span>
      </div>
      <canvas id="spark-${key}"></canvas>
    `;
    grid.appendChild(card);
  });

  Object.keys(SENSOR_META).forEach((key) => {
    const ctx = document.getElementById(`spark-${key}`);
    sparklines[key] = new Chart(ctx, {
      type: "line",
      data: { labels: [], datasets: [{ data: [], borderColor: "#5b8def", borderWidth: 1.5, pointRadius: 0, tension: 0.35 }] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
        scales: { x: { display: false }, y: { display: false } },
      },
    });
  });
}

function updateSensorCard(key, valor) {
  const el = document.getElementById(`val-${key}`);
  if (el) el.textContent = typeof valor === "number" ? valor.toFixed(1) : valor;

  const chart = sparklines[key];
  if (chart) {
    chart.data.labels.push("");
    chart.data.datasets[0].data.push(valor);
    if (chart.data.labels.length > 25) {
      chart.data.labels.shift();
      chart.data.datasets[0].data.shift();
    }
    chart.update("none");
  }
}

function updateAllSensorCards(reading) {
  if (!reading) return;
  Object.keys(SENSOR_META).forEach((key) => {
    if (typeof reading[key] === "number") updateSensorCard(key, reading[key]);
  });
}

// Beacon de estado global
function setEstadoGlobal(estado) {
  const beacon = document.getElementById("beacon");
  const valueEl = document.getElementById("beacon-value");
  beacon.dataset.estado = estado;
  valueEl.textContent = estado;
}

// Ticker MQTT en vivo
function pushTicker(topic, texto) {
  const track = document.getElementById("ticker-track");
  track.textContent = `${topic} → ${texto}`;
}

// Conexión MQTT (WebSocket) - solo estado global, ventilador y alarma
function connectMqtt() {
  const { host, wsPort } = window.MQTT_CONFIG;
  const url = `ws://${host}:${wsPort}/mqtt`;
  const client = mqtt.connect(url, { reconnectPeriod: 3000 });

  const TOPICS = [
    "edificio/estado/global",
    "edificio/actuadores/ventilador",
    "edificio/actuadores/alarma",
    "edificio/control/remoto",
  ];

  client.on("connect", () => {
    console.log("MQTT conectado:", url);
    TOPICS.forEach((t) => client.subscribe(t));
  });

  client.on("error", (err) => console.warn("MQTT error:", err.message));

  client.on("message", (topic, message) => {
    const texto = message.toString();
    onMqttMessage(topic, texto);
  });

  return client;
}

function onMqttMessage(topic, texto) {
  pushTicker(topic, texto);

  if (topic === "edificio/estado/global") {
    setEstadoGlobal(texto);
  }
  if (topic === "edificio/actuadores/ventilador") {
    console.log("Ventilador:", texto);
  }
  if (topic === "edificio/actuadores/alarma") {
    console.log("Alarma:", texto);
  }
}

// Botones de control remoto (texto plano, sin JSON)

function wireControlButtons(mqttClient) {
  document.querySelectorAll("[data-accion]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const accion = btn.dataset.accion;

      try {
        await fetch("/api/control", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ accion }),
        });
      } catch (e) {
        console.warn("No se pudo notificar al backend:", e);
      }

      if (mqttClient && mqttClient.connected) {
        mqttClient.publish("edificio/control/remoto", accion);
      }
      pushTicker("dashboard → control", accion);
    });
  });
}

// Gráfica principal (histórico vía REST)
async function loadMainChart(sensor) {
  let labels = [];
  let datos = [];

  if (sensor === "arm64") {
    const res = await fetch("/api/arm64/history?limit=15");
    const rows = await res.json();
    labels = rows.map((r) => r.timestamp);
    datos = rows.map((r) => r.avg);
  } else {
    const res = await fetch("/api/readings/history?limit=30");
    const rows = await res.json();
    labels = rows.map((r) => r.timestamp);
    datos = rows.map((r) => r[sensor]);
  }

  if (mainChart) mainChart.destroy();
  const ctx = document.getElementById("mainChart");
  mainChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: sensor,
        data: datos,
        borderColor: "#5b8def",
        backgroundColor: "rgba(91,141,239,0.12)",
        fill: true,
        tension: 0.3,
        pointRadius: 2,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#8ca0bf" }, grid: { color: "#223049" } },
        y: { ticks: { color: "#8ca0bf" }, grid: { color: "#223049" } },
      },
    },
  });
}

function wireChartTabs() {
  document.querySelectorAll("#chart-tabs .tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("#chart-tabs .tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      activeSensorTab = tab.dataset.sensor;
      loadMainChart(activeSensorTab);
    });
  });
}

// Tabla de historial (eventos / comandos / arm64)
const HISTORY_COLUMNS = {
  eventos: ["tipo", "descripcion", "estado_global", "timestamp"],
  comandos: ["accion", "origen", "timestamp"],
  arm64: ["max", "min", "avg", "count", "timestamp"],
};

async function loadHistoryTable(tabla) {
  const endpointMap = {
    eventos: "/api/events?limit=15",
    comandos: "/api/commands?limit=15",
    arm64: "/api/arm64/history?limit=15",
  };
  const res = await fetch(endpointMap[tabla]);
  const rows = await res.json();
  const cols = HISTORY_COLUMNS[tabla];

  const head = document.getElementById("historial-head");
  head.innerHTML = `<tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr>`;

  const body = document.getElementById("historial-body");
  body.innerHTML = rows
    .map((row) => `<tr>${cols.map((c) => `<td>${row[c] ?? "--"}</td>`).join("")}</tr>`)
    .join("");
}

function wireHistoryTabs() {
  document.querySelectorAll("#history-tabs .tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("#history-tabs .tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      activeHistoryTab = tab.dataset.tabla;
      loadHistoryTable(activeHistoryTab);
    });
  });
}

// Carga y refresco periódico de telemetría (mientras no haya MQTT de sensores)
async function refreshTelemetry() {
  try {
    const [statusRes, latestRes, arm64Res] = await Promise.all([
      fetch("/api/status"),
      fetch("/api/readings/latest"),
      fetch("/api/arm64/latest"),
    ]);
    const status = await statusRes.json();
    const latest = await latestRes.json();
    const arm64 = await arm64Res.json();

    if (status.estado) setEstadoGlobal(status.estado);
    updateAllSensorCards(latest);
    renderArm64(arm64);
  } catch (e) {
    console.warn("No se pudo refrescar la telemetría:", e);
  }
}

function renderArm64(r) {
  if (!r) return;
  document.getElementById("arm64-max").textContent = r.max ?? "--";
  document.getElementById("arm64-min").textContent = r.min ?? "--";
  document.getElementById("arm64-avg").textContent = r.avg ?? "--";
  document.getElementById("arm64-count").textContent = r.count ?? "--";
}

// Bootstrap
document.addEventListener("DOMContentLoaded", () => {
  buildSensorCards();
  wireChartTabs();
  wireHistoryTabs();

  const client = connectMqtt();
  wireControlButtons(client);

  refreshTelemetry();
  setInterval(refreshTelemetry, POLL_MS);

  loadMainChart(activeSensorTab);
  loadHistoryTable(activeHistoryTab);
});