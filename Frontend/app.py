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


def _strip_id(doc):
    """Quita _id de Mongo para que jsonify no falle con ObjectId."""
    if not doc:
        return doc
    out = dict(doc)
    out.pop("_id", None)
    return out


def _map_command(doc):
    """Alinea el esquema del Backend (comando) con el del dashboard (accion)."""
    doc = _strip_id(doc)
    return {
        "accion": doc.get("accion") or doc.get("comando"),
        "origen": doc.get("origen", "dashboard"),
        "timestamp": doc.get("timestamp"),
    }


def _map_arm64(doc):
    """Alinea el esquema del Backend (maximo/minimo/...) con el del dashboard (max/min/...)."""
    doc = _strip_id(doc)
    return {
        "max": doc.get("max", doc.get("maximo")),
        "min": doc.get("min", doc.get("minimo")),
        "avg": doc.get("avg", doc.get("promedio")),
        "count": doc.get("count", doc.get("cantidad")),
        "timestamp": doc.get("timestamp"),
    }


def _estado_de_doc(doc):
    if not doc:
        return None
    return doc.get("estado_global") or doc.get("estado_nuevo")


def _map_event(doc):
    doc = _strip_id(doc)
    if doc and not doc.get("estado_global"):
        doc["estado_global"] = doc.get("estado_nuevo") or "--"
    return doc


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
    actual = db.system_status.find_one(sort=[("timestamp", -1)])
    estado = _estado_de_doc(actual)
    if not estado:
        ultimo = db.events.find_one(sort=[("timestamp", -1)])
        estado = _estado_de_doc(ultimo) or "NORMAL"
    return jsonify({"estado": estado})


@app.route("/api/readings/latest")
def api_readings_latest():
    if USE_MOCK_DATA:
        return jsonify(_mock_reading())
    doc = db.sensor_readings.find_one(sort=[("timestamp", -1)])
    return jsonify(_strip_id(doc) or {})


@app.route("/api/readings/history")
def api_readings_history():
    limite = int(request.args.get("limit", 30))
    if USE_MOCK_DATA:
        return jsonify(_mock_readings_history(limite))
    cursor = db.sensor_readings.find().sort("timestamp", -1).limit(limite)
    return jsonify([_strip_id(d) for d in cursor][::-1])


@app.route("/api/events")
def api_events():
    limite = int(request.args.get("limit", 10))
    if USE_MOCK_DATA:
        return jsonify(_mock_events(limite))
    cursor = db.events.find().sort("timestamp", -1).limit(limite)
    return jsonify([_map_event(d) for d in cursor])


@app.route("/api/commands")
def api_commands():
    limite = int(request.args.get("limit", 10))
    if USE_MOCK_DATA:
        return jsonify(_mock_commands(limite))
    cursor = db.commands.find().sort("timestamp", -1).limit(limite)
    return jsonify([_map_command(d) for d in cursor])


@app.route("/api/arm64/latest")
def api_arm64_latest():
    if USE_MOCK_DATA:
        return jsonify(_mock_arm64(1)[0])
    doc = db.arm64_results.find_one(sort=[("timestamp", -1)])
    return jsonify(_map_arm64(doc) if doc else {})


@app.route("/api/arm64/history")
def api_arm64_history():
    limite = int(request.args.get("limit", 10))
    if USE_MOCK_DATA:
        return jsonify(_mock_arm64(limite)[::-1])
    cursor = db.arm64_results.find().sort("timestamp", -1).limit(limite)
    return jsonify([_map_arm64(d) for d in cursor][::-1])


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