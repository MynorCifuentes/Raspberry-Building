import time
import random
from config import ALIASES_COMANDOS, COMANDOS, INTERVALO_LECTURA, INTERVALO_ARM64
from mqtt_handler import MQTTHandler
from mongodb_handler import MongoDBHandler
import state_machine


def simular_sensores():
    return {
        "temperatura": round(random.uniform(20.0, 40.0), 1),
        "humedad":     round(random.uniform(30.0, 80.0), 1),
        "gas":         round(random.uniform(100.0, 500.0), 1),
        "distancia":   round(random.uniform(5.0, 100.0), 1),
        "luz":         round(random.uniform(100.0, 800.0), 1),
    }


def ejecutar_comando(comando):
    comando = ALIASES_COMANDOS.get(comando, comando)
    print(f"\n[COMANDO] Ejecutando: {comando}")

    if comando == COMANDOS["ABRIR_PUERTA"]:
        state_machine.abrir_puerta()
        mqtt.publicar_estado_puerta(state_machine.PUERTA_ABIERTA)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["CERRAR_PUERTA"]:
        state_machine.cerrar_puerta()
        mqtt.publicar_estado_puerta(state_machine.PUERTA_CERRADA)
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["ENCENDER_LUCES"]:
        state_machine.set_estado_luces("ENCENDIDO")
        mqtt.publicar_estado_luces("ENCENDIDO")
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["APAGAR_LUCES"]:
        state_machine.set_estado_luces("APAGADO")
        mqtt.publicar_estado_luces("APAGADO")
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["MODO_AUTO"]:
        if state_machine.modo_iluminacion != state_machine.MODO_AUTOMATICO:
            state_machine.alternar_modo_iluminacion()
            mqtt.publicar_estado_luces(state_machine.estado_luces)
            mongodb.guardar_comando(comando)

    elif comando == COMANDOS["MODO_MANUAL"]:
        if state_machine.modo_iluminacion != state_machine.MODO_MANUAL:
            state_machine.alternar_modo_iluminacion()
            mqtt.publicar_estado_luces(state_machine.estado_luces)
            mongodb.guardar_comando(comando)

    elif comando == COMANDOS["ACTIVAR_VENTILADOR"]:
        state_machine.estado_ventilador = "ON"
        mqtt.publicar_estado_ventilador("ON")
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["DESACTIVAR_VENTILADOR"]:
        state_machine.estado_ventilador = "OFF"
        mqtt.publicar_estado_ventilador("OFF")
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["SILENCIAR_ALARMA"]:
        state_machine.silenciar_alarma()
        mqtt.publicar_estado_alarma("OFF")
        mongodb.guardar_comando(comando)

    elif comando == COMANDOS["RESTABLECER"]:
        if state_machine.restablecer_estado():
            mqtt.publicar_estado_global(state_machine.obtener_estado_general())
            mqtt.publicar_estado_alarma("OFF")
            mongodb.guardar_comando(comando)
        else:
            print("[COMANDO] No se puede restablecer: condicion de emergencia activa")

    else:
        print(f"[COMANDO] Comando desconocido: {comando}")


if __name__ == "__main__":
    mqtt = MQTTHandler()
    mongodb = MongoDBHandler()

    mqtt.registrar_comando_callback(ejecutar_comando)
    mqtt.conectar()

    estado_global_anterior = state_machine.obtener_estado_general()
    contador_ciclos = 0

    print("\n[SISTEMA] Iniciando sistema del edificio inteligente")
    print("[SISTEMA] Modo: SIMULACION (sin hardware real)")

    try:
        while True:
            lectura = simular_sensores()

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
            state_machine.procesar_acceso(lectura["distancia"])
            state_machine.procesar_iluminacion(lectura["luz"])

            mqtt.publicar_estado_puerta(state_machine.estado_puerta)
            mqtt.publicar_estado_luces(state_machine.estado_luces)
            mqtt.publicar_estado_ventilador(state_machine.estado_ventilador)
            mqtt.publicar_estado_alarma(state_machine.estado_alarma)

            estado_global_actual = state_machine.obtener_estado_general()

            if estado_global_actual != estado_global_anterior:
                mqtt.publicar_estado_global(estado_global_actual)

                mongodb.guardar_evento(
                    "CAMBIO_ESTADO",
                    f"Estado cambio de {estado_global_anterior} a {estado_global_actual}",
                    {
                        "estado_anterior": estado_global_anterior,
                        "estado_nuevo": estado_global_actual,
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

            contador_ciclos += 1
            if contador_ciclos >= INTERVALO_ARM64:
                print("\n[ARM64] >>> Aqui se ejecutaria el modulo ARM64 <<<")
                print(f"[ARM64] Se generaria datos.txt con {INTERVALO_ARM64} lecturas")
                contador_ciclos = 0

            state_machine.mostrar_estado()
            time.sleep(INTERVALO_LECTURA)

    except KeyboardInterrupt:
        print("\n[SISTEMA] Deteniendo sistema...")
        mqtt.desconectar()
        mongodb.cerrar()
        print("[SISTEMA] Sistema detenido correctamente")
