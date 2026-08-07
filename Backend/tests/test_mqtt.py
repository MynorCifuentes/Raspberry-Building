import paho.mqtt.client as mqtt
import time

BROKER = "broker.emqx.io"
PORT = 1883
TOPIC = "edificio/control/remoto"

def on_connect(client, userdata, flags, rc):
    print(f"¡Conectado al broker MQTT EMQX! (Código de estado: {rc})")

    client.subscribe(TOPIC)
    print(f"Suscrito y escuchando en el topic: {TOPIC}")

def on_message(client, userdata, msg):
    mensaje = msg.payload.decode('utf-8')
    print(f"\n[NUEVO MENSAJE RECIBIDO]")
    print(f"Topic: {msg.topic}")
    print(f"Comando: {mensaje}")

client = mqtt.Client()

client.on_connect = on_connect
client.on_message = on_message

try:

    print("Conectando al broker...")
    client.connect(BROKER, PORT, 60)

    client.loop_start()

    time.sleep(2)

    print("\nEnviando mensaje de prueba desde Python...")
    client.publish(TOPIC, "ABRIR_PUERTA")

    time.sleep(5)

except Exception as e:
    print(f"Hubo un error: {e}")
finally:
    client.loop_stop()
    print("\nPrueba MQTT finalizada.")