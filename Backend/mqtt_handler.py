import paho.mqtt.client as mqtt
from config import BROKER_HOST, BROKER_PORT, TOPICS, TOPIC_WILDCARD


class MQTTHandler:
    def __init__(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self._comando_callback = None
        self._puerta_callback = None

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        print(f"[MQTT] Conectado al broker {BROKER_HOST}:{BROKER_PORT}")
        client.subscribe(TOPIC_WILDCARD)
        print(f"[MQTT] Suscrito a {TOPIC_WILDCARD}")

    def _on_message(self, client, userdata, msg):
        topic = msg.topic
        payload = msg.payload.decode("utf-8")
        print(f"[MQTT] Mensaje recibido - Topic: {topic} | Payload: {payload}")

        if topic == TOPICS["control_remoto"] and self._comando_callback:
            self._comando_callback(payload)
        elif topic == TOPICS["actuador_puerta"] and self._puerta_callback:
            self._puerta_callback(payload)

    def conectar(self):
        print(f"[MQTT] Conectando a {BROKER_HOST}:{BROKER_PORT}...")
        self.client.connect(BROKER_HOST, BROKER_PORT, 60)
        self.client.loop_start()

    def desconectar(self):
        self.client.loop_stop()
        self.client.disconnect()
        print("[MQTT] Desconectado del broker")

    def registrar_comando_callback(self, callback):
        self._comando_callback = callback

    def registrar_puerta_callback(self, callback):
        self._puerta_callback = callback

    # publicación

    def publicar_sensores(self, temperatura, humedad, gas, distancia, luz):
        self.client.publish(TOPICS["sensor_temperatura"], str(temperatura))
        self.client.publish(TOPICS["sensor_humedad"], str(humedad))
        self.client.publish(TOPICS["sensor_gas"], str(gas))
        self.client.publish(TOPICS["sensor_distancia"], str(distancia))
        self.client.publish(TOPICS["sensor_luz"], str(luz))
        print(f"[MQTT] Sensores publicados - T:{temperatura} H:{humedad} G:{gas} D:{distancia} L:{luz}")

    def publicar_estado_puerta(self, estado):
        self.client.publish(TOPICS["actuador_puerta"], estado)

    def publicar_estado_luces(self, estado):
        self.client.publish(TOPICS["actuador_luces"], estado)

    def publicar_comando_actuador(self, comando):
        """Re-emite el comando canonico hacia el topic que ejecutan los
        actuadores fisicos (sensores/main.py se suscribe a este topic)."""
        self.client.publish(TOPICS["control_actuadores"], comando)
        print(f"[MQTT] Comando hacia actuadores publicada: {comando}")

    def publicar_estado_ventilador(self, estado):
        self.client.publish(TOPICS["actuador_ventilador"], estado)

    def publicar_estado_alarma(self, estado):
        self.client.publish(TOPICS["actuador_alarma"], estado)

    def publicar_estado_global(self, estado):
        self.client.publish(TOPICS["estado_global"], estado, retain=True)
        print(f"[MQTT] Estado global publicado (retain): {estado}")

    def publicar_resultado_arm64(self, maximo, minimo, promedio, cantidad):
        payload = f"MÁX={maximo}\nMIN={minimo}\nAVG={promedio}\nCOUNT={cantidad}"
        self.client.publish(TOPICS["arm64_resultados"], payload)
        print(f"[MQTT] Resultado ARM64 publicado: {payload}")
