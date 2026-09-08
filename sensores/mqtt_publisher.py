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

BROKER_HOST = os.getenv("MQTT_HOST", "broker.emqx.io")
BROKER_PORT = int(os.getenv("MQTT_PORT", "1883"))


class MqttPublisher:
    def __init__(self, host: str = BROKER_HOST, port: int = BROKER_PORT):
        self.host = host
        self.port = port
        self.client = None
        self.conectado = False

    def conectar(self) -> bool:
        try:
            import paho.mqtt.client as mqtt
        except ImportError:
            print("[MQTT] paho-mqtt no instalado. pip install paho-mqtt")
            return False

        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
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
