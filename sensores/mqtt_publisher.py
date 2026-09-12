"""Publicador MQTT minimo para el modulo de sensores (Pi 5).

Publica en los topics del requerimiento hacia broker.emqx.io
(o MQTT_HOST / MQTT_PORT desde variables de entorno).

Si paho-mqtt no esta instalado o el broker falla, el hardware
sigue trabajando; solo se omite la publicacion en la nube.
"""
from __future__ import annotations

import os

TOPICS = {
    "temperatura": "edificio/sensores/temperatura",
    "humedad": "edificio/sensores/humedad",
    "gas": "edificio/sensores/gas",
    "distancia": "edificio/sensores/distancia",
    "luz": "edificio/sensores/luz",
    "puerta": "edificio/actuadores/puerta",
    "luces": "edificio/actuadores/luces",
    "ventilador": "edificio/actuadores/ventilador",
    "alarma": "edificio/actuadores/alarma",
    "estado_global": "edificio/estado/global",
}

# Dashboard publica en remoto; el Backend reenvia el comando canonico a actuadores
TOPICS_COMANDO = (
    "edificio/control/remoto",
    "edificio/control/actuadores",
)

BROKER_HOST = os.getenv("MQTT_HOST", "broker.emqx.io")
BROKER_PORT = int(os.getenv("MQTT_PORT", "1883"))


class MqttPublisher:
    def __init__(self, host: str = BROKER_HOST, port: int = BROKER_PORT):
        self.host = host
        self.port = port
        self.client = None
        self.conectado = False
        self._comando_callback = None

    def registrar_comando_callback(self, callback) -> None:
        self._comando_callback = callback

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        for topic in TOPICS_COMANDO:
            client.subscribe(topic)
            print(f"[MQTT] Sensores suscritos a {topic}")

    def _on_message(self, client, userdata, msg):
        if self._comando_callback is None:
            return
        if msg.topic not in TOPICS_COMANDO:
            return
        try:
            payload = msg.payload.decode("utf-8").strip()
        except Exception:
            return
        if not payload:
            return
        try:
            self._comando_callback(payload)
        except Exception as exc:
            print(f"[MQTT] Error ejecutando comando '{payload}': {exc}")

    def conectar(self) -> bool:
        try:
            import paho.mqtt.client as mqtt
        except ImportError:
            print("[MQTT] paho-mqtt no instalado. pip install paho-mqtt")
            return False

        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            self.client.on_connect = self._on_connect
            self.client.on_message = self._on_message
            self.client.connect(self.host, self.port, 60)
            self.client.loop_start()
            self.conectado = True
            print(f"[MQTT] Sensores publicados hacia {self.host}:{self.port}")
            return True
        except Exception as exc:
            print(f"[MQTT] No se pudo conectar ({exc}). Continua sin nube.")
            self.client = None
            self.conectado = False
            return False

    def _pub(self, topic: str, payload) -> None:
        if not self.conectado or self.client is None:
            return
        try:
            self.client.publish(topic, str(payload))
        except Exception as exc:
            print(f"[MQTT] Error publicando {topic}: {exc}")

    def publicar_comando(self, comando: str) -> None:
        """Mismo topic que el dashboard, para que el Backend actualice el estado global."""
        self._pub(TOPICS_COMANDO[0], comando)

    def publicar_ciclo(
        self,
        *,
        temperatura,
        humedad,
        gas,
        distancia,
        luz,
        puerta_abierta: bool,
        luces_on: bool,
        ventilador_activo: bool,
        alarma_on: bool,
        estado_global: str,
        modo_luces: str,
    ) -> None:
        if temperatura is not None:
            self._pub(TOPICS["temperatura"], round(float(temperatura), 1))
        if humedad is not None:
            self._pub(TOPICS["humedad"], round(float(humedad), 1))

        # gas/luz en maqueta son 0/1; se publican tal cual
        self._pub(TOPICS["gas"], gas)
        self._pub(TOPICS["distancia"], round(float(distancia), 1))
        self._pub(TOPICS["luz"], luz)

        self._pub(TOPICS["puerta"], "ABIERTA" if puerta_abierta else "CERRADA")
        self._pub(TOPICS["luces"], f"{'ENCENDIDO' if luces_on else 'APAGADO'}|{modo_luces}")
        self._pub(TOPICS["ventilador"], "ON" if ventilador_activo else "OFF")
        self._pub(TOPICS["alarma"], "ON" if alarma_on else "OFF")
        self._pub(TOPICS["estado_global"], estado_global)

    def desconectar(self) -> None:
        if self.client is None:
            return
        try:
            self.client.loop_stop()
            self.client.disconnect()
            print("[MQTT] Sensores desconectados del broker")
        except Exception:
            pass
        self.conectado = False
        self.client = None
