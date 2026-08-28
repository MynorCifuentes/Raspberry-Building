import os
import time
from datetime import datetime
import pymongo
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
import state_machine

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
cliente_mongo = pymongo.MongoClient(MONGO_URI)
db = cliente_mongo["edificio_iot"]

BROKER = "broker.emqx.io"
TOPIC_ESTADO = "edificio/estado/global"

def on_connect(client, userdata, flags, rc):
    print("Conectado al broker")
    client.subscribe("edificio/control>/remoto")

def on_message(client, userdata, msg):
    print(f"\nCOMANDO RECIBIDO  Topic: {msg.topic} | Mensage: {msg.payload.decode('utf-8')} ")

cliente_mqtt = mqtt.Client()
cliente_mqtt.on_connect = on_connect
cliente_mqtt.on_message = on_message
cliente_mqtt.connect(BROKER, 1883, 60)
cliente_mqtt.loop_start()

estado_global_anterior = state_machine.obtener_estado_general()

print(" Iniciando sistema integrado")
try:
    while True:
        temp = 40.0
        hum = 50.0
        gas = 400.0

        db["sensor_readings"].insert_one({
            "temperatura" : temp,
            "humedad": hum,
            "gas": gas,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

        state_machine.procesar_monitoreo_ambiental(temp, hum)
        state_machine.procesar_deteccion_gas(gas)

        estado_global_actual = state_machine.obtener_estado_general()

        if estado_global_actual != estado_global_anterior:
            print(f" ESTADO CAMBIO A: {estado_global_actual}")

            cliente_mqtt.publish(TOPIC_ESTADO, estado_global_actual)

            db ["events"].insert_one({
                "Evento": "CAMBIO DE ESTADO",
                "Estado general": estado_global_actual,
                "Estado temperatura": state_machine.estado_temperatura,
                "Temperatura": f"Temperatura: {temp}°C, Humedad: {hum}%",
                "Estado gas": state_machine.estado_gas,
                "Gas": f"Nivel: {gas}",
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

            estado_global_anterior = estado_global_actual

        time.sleep(5)

except KeyboardInterrupt:
    print("\nSistema detenido.")
    cliente_mqtt.loop_stop()


        

