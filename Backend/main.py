import time
from config import ALIASES_COMANDOS, COMANDOS, INTERVALO_LECTURA, INTERVALO_ARM64, SENSOR_SOURCE
from mqtt_handler import MQTTHandler
from mongodb_handler import MongoDBHandler
from arm64_handler import Arm64Handler
from sensor_reader import SensorReader
import state_machine


def ejecutar_comando(comando):
    comando = ALIASES_COMANDOS.get(comando, comando)
    print(f"\n[COMANDO] Ejecutando: {comando}")

    if comando == COMANDOS["ABRIR_PUERTA"]:
        state_machine.abrir_puerta()
        mqtt.publicar_estado_puerta(state_machine.PUERTA_ABIERTA)
        mqtt.publicar_comando_actuador(comando)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["CERRAR_PUERTA"]:
        state_machine.cerrar_puerta()
        mqtt.publicar_estado_puerta(state_machine.PUERTA_CERRADA)
        mqtt.publicar_comando_actuador(comando)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["ENCENDER_LUCES"]:
        state_machine.set_estado_luces("ENCENDIDO")
        mqtt.publicar_estado_luces(state_machine.formato_luces())
        mqtt.publicar_comando_actuador(comando)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["APAGAR_LUCES"]:
        state_machine.set_estado_luces("APAGADO")
        mqtt.publicar_estado_luces(state_machine.formato_luces())
        mqtt.publicar_comando_actuador(comando)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["MODO_AUTO"]:
        if state_machine.modo_iluminacion != state_machine.MODO_AUTOMATICO:
            state_machine.alternar_modo_iluminacion()
            mqtt.publicar_estado_luces(state_machine.formato_luces())
            mqtt.publicar_comando_actuador(comando)
            mongodb.guardar_comando(comando)

    elif comando == COMANDOS["MODO_MANUAL"]:
        if state_machine.modo_iluminacion != state_machine.MODO_MANUAL:
            state_machine.alternar_modo_iluminacion()
            mqtt.publicar_estado_luces(state_machine.formato_luces())
            mqtt.publicar_comando_actuador(comando)
            mongodb.guardar_comando(comando)

    elif comando == COMANDOS["ACTIVAR_VENTILADOR"]:
        state_machine.estado_ventilador = "ON"
        mqtt.publicar_estado_ventilador("ON")
        mqtt.publicar_comando_actuador(comando)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["DESACTIVAR_VENTILADOR"]:
        state_machine.estado_ventilador = "OFF"
        mqtt.publicar_estado_ventilador("OFF")
        mqtt.publicar_comando_actuador(comando)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["SILENCIAR_ALARMA"]:
        state_machine.silenciar_alarma()
        mqtt.publicar_estado_alarma("OFF")
        mqtt.publicar_comando_actuador(comando)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["RESTABLECER"]:
        if state_machine.restablecer_estado():
            mqtt.publicar_estado_global(state_machine.obtener_estado_general())
            mqtt.publicar_estado_alarma("OFF")
            mqtt.publicar_comando_actuador(comando)
            mongodb.guardar_comando(comando)
        else:
            print("[COMANDO] No se puede restablecer: condicion de emergencia activa")

    else:
        print(f"[COMANDO] Comando desconocido: {comando}")


def on_estado_puerta_mqtt(estado):
    """Sincroniza estado de puerta publicado por el hardware via MQTT.
    Si el hardware abre la puerta por el sensor de proximidad (y no fue por comando
    ni emergencia), registra el evento de apertura en MongoDB.
    """
    if estado == state_machine.PUERTA_ABIERTA:
        if state_machine.registrar_apertura_sensor():
            mongodb.guardar_evento_puerta(
                distancia=None,
                estado_global=state_machine.obtener_estado_general(),
                origen="sensor_ultrasonico_mqtt",
            )
    elif estado == state_machine.PUERTA_CERRADA:
        if not state_machine.en_emergencia():
            state_machine.estado_puerta = state_machine.PUERTA_CERRADA


if __name__ == "__main__":
    mqtt = MQTTHandler()
    mongodb = MongoDBHandler()
    arm64 = Arm64Handler()
    sensores = SensorReader()

    mqtt.registrar_comando_callback(ejecutar_comando)
    mqtt.registrar_puerta_callback(on_estado_puerta_mqtt)
    mqtt.conectar()

    estado_global_anterior = state_machine.obtener_estado_general()

    print("\n[SISTEMA] Iniciando sistema del edificio inteligente")
    print(f"[SISTEMA] Fuente sensores: {SENSOR_SOURCE}")
    print(f"[SISTEMA] ARM64 cada {INTERVALO_ARM64} lecturas -> {arm64.binary}")

    try:
        while True:
            lectura = sensores.leer()

            # sensores/main.py ya publica edificio/sensores/* en vivo.
            # Republicar desde data/*.txt (cada ~20s, gas/luz mapeados a ppm)
            # pisa el dashboard y parece que gas y luz no cambian.
            if lectura.get("fuente") != "archivos":
                mqtt.publicar_sensores(
                    lectura["temperatura"],
                    lectura["humedad"],
                    lectura["gas"],
                    lectura["distancia"],
                    lectura["luz"],
                )

            mongodb.guardar_lectura_sensor(
                lectura["temperatura"],
                lectura["humedad"],
                lectura["gas"],
                lectura["distancia"],
                lectura["luz"],
            )

            state_machine.procesar_monitoreo_ambiental(
                lectura["temperatura"], lectura["humedad"]
            )
            state_machine.procesar_deteccion_gas(lectura["gas"])
            apertura_sensor = state_machine.procesar_acceso(lectura["distancia"])
            state_machine.procesar_iluminacion(lectura["luz"])

            estado_global_actual = state_machine.obtener_estado_general()

            if apertura_sensor:
                mongodb.guardar_evento_puerta(
                    distancia=lectura["distancia"],
                    estado_global=estado_global_actual,
                    origen="sensor_ultrasonico",
                )

            # El hardware ya publica actuadores y estado global cada ciclo.
            # Si el Backend los republica cada 5s, el dashboard parpadea
            # entre el GPIO real y la copia atrasada de data/*.txt.
            if lectura.get("fuente") != "archivos":
                mqtt.publicar_estado_puerta(state_machine.estado_puerta)
                mqtt.publicar_estado_luces(state_machine.formato_luces())
                mqtt.publicar_estado_ventilador(state_machine.estado_ventilador)
                mqtt.publicar_estado_alarma(state_machine.estado_alarma)
                if estado_global_actual != estado_global_anterior:
                    mqtt.publicar_estado_global(estado_global_actual)

            if estado_global_actual != estado_global_anterior:
                mongodb.guardar_evento(
                    "CAMBIO_ESTADO",
                    f"Estado cambio de {estado_global_anterior} a {estado_global_actual}",
                    {
                        "estado_anterior": estado_global_anterior,
                        "estado_nuevo": estado_global_actual,
                        "estado_global": estado_global_actual,
                        "temperatura": lectura["temperatura"],
                        "gas": lectura["gas"],
                    },
                )
                estado_global_anterior = estado_global_actual

            mongodb.actualizar_estado_sistema(
                estado_global=state_machine.obtener_estado_general(),
                estado_puerta=state_machine.estado_puerta,
                estado_luces=state_machine.estado_luces,
                modo_luz=state_machine.modo_iluminacion,
                estado_ventilador=state_machine.estado_ventilador,
                estado_alarma=state_machine.estado_alarma,
            )

            # Acumular temperatura para el modulo ARM64
            arm64.agregar_temperatura(lectura["temperatura"])
            if arm64.listo():
                try:
                    stats = arm64.procesar()
                    if stats:
                        mongodb.guardar_resultado_arm64(
                            stats["maximo"],
                            stats["minimo"],
                            stats["promedio"],
                            stats["cantidad"],
                        )
                        mqtt.publicar_resultado_arm64(
                            stats["maximo"],
                            stats["minimo"],
                            stats["promedio"],
                            stats["cantidad"],
                        )
                except Exception as exc:
                    print(f"[ARM64] Error al procesar: {exc}")

            state_machine.mostrar_estado()
            time.sleep(INTERVALO_LECTURA)

    except KeyboardInterrupt:
        print("\n[SISTEMA] Deteniendo sistema...")
        mqtt.desconectar()
        mongodb.cerrar()
        print("[SISTEMA] Sistema detenido correctamente")
