import os
import random
import time
from datetime import datetime, timedelta

from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

# Un solo .env en Backend/ sirve para toda la Pi
_BACKEND_ENV = Path(__file__).resolve().parent.parent / "Backend" / ".env"
load_dotenv(_BACKEND_ENV)
load_dotenv()  # fallback: Frontend/.env si existe

USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "true").lower() == "true"
MQTT_HOST = os.getenv("MQTT_HOST", "broker.emqx.io")
MQTT_WS_PORT = os.getenv("MQTT_WS_PORT", "8083")
MQTT_WSS_PORT = os.getenv("MQTT_WSS_PORT", "8084")

app = Flask(__name__)
CORS(app)

db = None
if not USE_MOCK_DATA:
    import pymongo

    cliente_mongo = pymongo.MongoClient(os.getenv("MONGO_URI"))
    db = cliente_mongo[os.getenv("MONGO_DB_NAME", "edificio_iot")]


def _mock_reading():
    return {
        "temperatura": round(random.uniform(20, 32), 1),
        "humedad": round(random.uniform(35, 70), 1),
        "gas": round(random.uniform(50, 400), 1),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def _mock_readings_history(n=30):
    ahora = datetime.now()
    out = []
    for i in range(n):
        r = _mock_reading()
        r["timestamp"] = (ahora - timedelta(minutes=(n - i) * 2)).strftime("%Y-%m-%d %H:%M:%S")
        out.append(r)
    return out


def _mock_events(n=10):
    ahora = datetime.now()
    tipos = ["CAMBIO_ESTADO", "INICIO_SISTEMA", "PUERTA_ABIERTA"]
    estados = ["NORMAL", "ADVERTENCIA", "EMERGENCIA"]
    return [
        {
            "tipo": random.choice(tipos),
            "descripcion": "Evento generado en modo demo",
            "estado_global": random.choice(estados),
            "timestamp": (ahora - timedelta(minutes=i * 7)).strftime("%Y-%m-%d %H:%M:%S"),
        }
        for i in range(n)
    ]


def _mock_commands(n=10):
    acciones = [
        "ABRIR_PUERTA", "CERRAR_PUERTA", "LUCES_ON", "LUCES_OFF",
        "LUCES_AUTO", "LUCES_MANUAL", "VENTILADOR_ON", "VENTILADOR_OFF",
        "SILENCIAR_ALARMA", "RESET_EMERGENCIA",
    ]
    ahora = datetime.now()
    return [
        {
            "accion": random.choice(acciones),
            "origen": random.choice(["dashboard", "panel_fisico"]),
            "timestamp": (ahora - timedelta(minutes=i * 5)).strftime("%Y-%m-%d %H:%M:%S"),
        }
        for i in range(n)
    ]


def _mock_arm64(n=10):
    ahora = datetime.now()
    out = []
    for i in range(n):
        datos = [random.randint(18, 33) for _ in range(20)]
        out.append({
            "max": max(datos), "min": min(datos), "avg": sum(datos) // len(datos),
            "count": len(datos),
            "timestamp": (ahora - timedelta(minutes=i * 15)).strftime("%Y-%m-%d %H:%M:%S"),
        })
    return out


@app.route("/")
def index():
    return render_template(
        "index.html",
        mqtt_host=MQTT_HOST,
        mqtt_ws_port=MQTT_WS_PORT,
        mqtt_wss_port=MQTT_WSS_PORT,
    )


@app.route("/api/status")
def api_status():
    if USE_MOCK_DATA:
        return jsonify({"estado": random.choice(["NORMAL", "NORMAL", "ADVERTENCIA"])})
    ultimo = db.events.find_one(sort=[("timestamp", -1)])
    estado = ultimo["estado_global"] if ultimo else "NORMAL"
    return jsonify({"estado": estado})


@app.route("/api/readings/latest")
def api_readings_latest():
    if USE_MOCK_DATA:
        return jsonify(_mock_reading())
    doc = db.sensor_readings.find_one(sort=[("timestamp", -1)])
    return jsonify(doc or {})


@app.route("/api/readings/history")
def api_readings_history():
    limite = int(request.args.get("limit", 30))
    if USE_MOCK_DATA:
        return jsonify(_mock_readings_history(limite))
    cursor = db.sensor_readings.find().sort("timestamp", -1).limit(limite)
    return jsonify(list(cursor)[::-1])


@app.route("/api/events")
def api_events():
    limite = int(request.args.get("limit", 10))
    if USE_MOCK_DATA:
        return jsonify(_mock_events(limite))
    cursor = db.events.find().sort("timestamp", -1).limit(limite)
    return jsonify(list(cursor))


@app.route("/api/commands")
def api_commands():
    limite = int(request.args.get("limit", 10))
    return jsonify(_mock_commands(limite))


@app.route("/api/arm64/latest")
def api_arm64_latest():
    return jsonify(_mock_arm64(1)[0])


@app.route("/api/arm64/history")
def api_arm64_history():
    limite = int(request.args.get("limit", 10))
    return jsonify(_mock_arm64(limite)[::-1])


@app.route("/api/control", methods=["POST"])
def api_control():
    body = request.get_json(force=True)
    accion = body.get("accion")
    if not accion:
        return jsonify({"ok": False, "error": "falta 'accion'"}), 400
    print(f"[control] comando recibido desde el dashboard: {accion}")
    return jsonify({"ok": True, "accion": accion, "timestamp": time.time()})


if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)