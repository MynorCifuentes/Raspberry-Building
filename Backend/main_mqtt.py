import paho.mqtt.client as mqtt
import time

BROKER = "broker.emqx.io"
PORT = 1883

TOPIC_ESTADO_GLOBAL = "edificio/estado/global"
TOPIC_CONTROL_REMOTO = "edificio/control/remoto"
TOPIC_ACTUADOR_VENTILADOR = "edificio/actuadores/ventilador"
TOPIC_ACTUADOR_ALARMA = "edificio/actuadores/alarma"

ESTADO_NORMAL = "NORMAL"
ESTADO_ADVERTENCIA = "ADVERTENCIA"
ESTADO_EMERGENCIA = "EMERGENCIA"

estado_temperatura = ESTADO_NORMAL
estado_gas = ESTADO_NORMAL
estado_global_actual = ESTADO_NORMAL

UMBRAL_TEMP_ALTA = 30.0
UMBRAL_TEMP_EMERGENCIA = 35.0
UMBRAL_GAS_ALTO = 300.0
UMBRAL_GAS_EMERGENCIA = 400.0

def obtener_estado_general():
    """Evalúa el estado más crítico de los subsistemas."""
    if estado_temperatura == ESTADO_EMERGENCIA or estado_gas == ESTADO_EMERGENCIA:
        return ESTADO_EMERGENCIA
    if estado_temperatura == ESTADO_ADVERTENCIA or estado_gas == ESTADO_ADVERTENCIA:
        return ESTADO_ADVERTENCIA
    return ESTADO_NORMAL

def evaluar_cambio_global(client):
    """Verifica si el estado del edificio cambió y lo publica en MQTT."""
    global estado_global_actual
    nuevo_estado = obtener_estado_general()
    
    if estado_global_actual != nuevo_estado:
        estado_global_actual = nuevo_estado
        print(f"\n[MQTT] Publicando nuevo ESTADO GLOBAL: {estado_global_actual}")
        # ¡Aquí ocurre la magia de MQTT! Enviamos el estado a la red.
        client.publish(TOPIC_ESTADO_GLOBAL, estado_global_actual)

def procesar_monitoreo_ambiental(client, temperatura, humedad):
    global estado_temperatura
    estado_anterior = estado_temperatura

    if temperatura >= UMBRAL_TEMP_EMERGENCIA:
        estado_temperatura = ESTADO_EMERGENCIA
    elif temperatura >= UMBRAL_TEMP_ALTA:
        estado_temperatura = ESTADO_ADVERTENCIA
    else:  
        estado_temperatura = ESTADO_NORMAL

    if estado_anterior != estado_temperatura:
        if estado_temperatura == ESTADO_EMERGENCIA:
            print(f"\n[TEMP] EMERGENCIA: {temperatura}°C. Activando ventilador.")
            client.publish(TOPIC_ACTUADOR_VENTILADOR, "ON")
        elif estado_temperatura == ESTADO_ADVERTENCIA:
            print(f"\n[TEMP] ADVERTENCIA: {temperatura}°C. Activando ventilador.")
            client.publish(TOPIC_ACTUADOR_VENTILADOR, "ON")
        elif estado_temperatura == ESTADO_NORMAL:
            print(f"\n[TEMP] NORMAL: {temperatura}°C. Apagando ventilador.")
            client.publish(TOPIC_ACTUADOR_VENTILADOR, "OFF")
            
    evaluar_cambio_global(client)

def procesar_deteccion_gas(client, nivel_gas):
    global estado_gas
    estado_anterior = estado_gas

    if nivel_gas >= UMBRAL_GAS_EMERGENCIA:
        estado_gas = ESTADO_EMERGENCIA
    elif nivel_gas >= UMBRAL_GAS_ALTO:
        estado_gas = ESTADO_ADVERTENCIA
    else:  
        estado_gas = ESTADO_NORMAL

    if estado_anterior != estado_gas:
        if estado_gas == ESTADO_EMERGENCIA:
            print(f"\n[GAS] EMERGENCIA: Nivel {nivel_gas}. Activando alarma.")
            client.publish(TOPIC_ACTUADOR_ALARMA, "ON")
        elif estado_gas == ESTADO_NORMAL:
            print(f"\n[GAS] NORMAL: Nivel {nivel_gas}. Apagando alarma.")
            client.publish(TOPIC_ACTUADOR_ALARMA, "OFF")
            
    evaluar_cambio_global(client)

def on_connect(client, userdata, flags, rc):
    print("¡Conectado al broker MQTT EMQX!")
    client.subscribe(TOPIC_CONTROL_REMOTO) # Escuchamos al Dashboard
    print(f"Escuchando comandos en: {TOPIC_CONTROL_REMOTO}\n")

def on_message(client, userdata, msg):
    comando = msg.payload.decode('utf-8')
    print(f"\n[DASHBOARD WEB] Comando recibido: {comando}")
    if comando == "ABRIR_PUERTA":
        print("-> Python le dice al servomotor que se mueva.")

if __name__ == "__main__":
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message

    print("Conectando al broker...")
    client.connect(BROKER, PORT, 60)
    client.loop_start() 
    time.sleep(2)

    print("--- INICIANDO SIMULACIÓN DE SENSORES ---")
    
    time.sleep(2)
    procesar_monitoreo_ambiental(client, 25.0, 50.0) # Todo normal
    
    time.sleep(2)
    procesar_monitoreo_ambiental(client, 32.0, 45.0) # Sube la temperatura (Advertencia)
    
    time.sleep(2)
    procesar_deteccion_gas(client, 500.0) # Fuga de gas (Emergencia)

    time.sleep(5)
    client.loop_stop()