from config import (
    UMBRAL_TEMP_ALTA, UMBRAL_TEMP_EMERGENCIA,
    UMBRAL_GAS_ALTO, UMBRAL_GAS_EMERGENCIA,
    UMBRAL_LUZ_BAJA,
)

# Estados de alarmas
ESTADO_NORMAL = "NORMAL"
ESTADO_ADVERTENCIA = "ADVERTENCIA"
ESTADO_EMERGENCIA = "EMERGENCIA"

# Estados de subsistemas
estado_temperatura = ESTADO_NORMAL
estado_gas = ESTADO_NORMAL

# Puerta
PUERTA_ABIERTA = "ABIERTA"
PUERTA_CERRADA = "CERRADA"
estado_puerta = PUERTA_CERRADA

# Luces
MODO_AUTOMATICO = "AUTOMATICO"
MODO_MANUAL = "MANUAL"
modo_iluminacion = MODO_AUTOMATICO
estado_luces = "APAGADO"

# Actuadores
estado_ventilador = "OFF"
estado_alarma = "OFF"


def procesar_monitoreo_ambiental(temperatura, humedad):
    global estado_temperatura, estado_ventilador

    estado_anterior = estado_temperatura

    if temperatura >= UMBRAL_TEMP_EMERGENCIA:
        estado_temperatura = ESTADO_EMERGENCIA
    elif temperatura >= UMBRAL_TEMP_ALTA:
        estado_temperatura = ESTADO_ADVERTENCIA
    else:
        estado_temperatura = ESTADO_NORMAL

    cambio = estado_anterior != estado_temperatura

    if temperatura >= UMBRAL_TEMP_ALTA:
        estado_ventilador = "ON"
    else:
        estado_ventilador = "OFF"

    if cambio:
        print(f"[STATE] Temp: {estado_anterior} -> {estado_temperatura} ({temperatura}C)")

    return cambio


def procesar_deteccion_gas(nivel_gas):
    global estado_gas, estado_alarma

    estado_anterior = estado_gas

    if nivel_gas >= UMBRAL_GAS_EMERGENCIA:
        estado_gas = ESTADO_EMERGENCIA
    elif nivel_gas >= UMBRAL_GAS_ALTO:
        estado_gas = ESTADO_ADVERTENCIA
    else:
        estado_gas = ESTADO_NORMAL

    cambio = estado_anterior != estado_gas

    if nivel_gas >= UMBRAL_GAS_EMERGENCIA:
        estado_alarma = "ON"
    else:
        estado_alarma = "OFF"

    if cambio:
        print(f"[STATE] Gas: {estado_anterior} -> {estado_gas} (nivel: {nivel_gas})")

    return cambio


def procesar_acceso(distancia):
    global estado_puerta

    if distancia <= 30.0:
        estado_puerta = PUERTA_ABIERTA
    else:
        estado_puerta = PUERTA_CERRADA


def procesar_iluminacion(nivel_luz):
    global estado_luces

    if modo_iluminacion == MODO_AUTOMATICO:
        if nivel_luz < UMBRAL_LUZ_BAJA:
            estado_luces = "ENCENDIDO"
        else:
            estado_luces = "APAGADO"


def alternar_modo_iluminacion():
    global modo_iluminacion
    if modo_iluminacion == MODO_AUTOMATICO:
        modo_iluminacion = MODO_MANUAL
    else:
        modo_iluminacion = MODO_AUTOMATICO
    print(f"[STATE] Modo iluminacion: {modo_iluminacion}")
    return modo_iluminacion


def set_estado_luces(estado):
    global estado_luces
    if modo_iluminacion == MODO_MANUAL:
        estado_luces = estado
        print(f"[STATE] Luces: {estado_luces}")


def abrir_puerta():
    global estado_puerta
    estado_puerta = PUERTA_ABIERTA
    print(f"[STATE] Puerta: {PUERTA_ABIERTA}")


def cerrar_puerta():
    global estado_puerta
    estado_puerta = PUERTA_CERRADA
    print(f"[STATE] Puerta: {PUERTA_CERRADA}")


def silenciar_alarma():
    global estado_alarma
    estado_alarma = "OFF"
    print("[STATE] Alarma silenciada")


def restablecer_estado():
    global estado_gas, estado_alarma
    if estado_gas == ESTADO_EMERGENCIA:
        print("[STATE] No se puede restablecer: gas sigue en emergencia")
        return False
    estado_gas = ESTADO_NORMAL
    estado_alarma = "OFF"
    print("[STATE] Estado restablecido a NORMAL")
    return True


def obtener_estado_general():
    if estado_gas == ESTADO_EMERGENCIA:
        return ESTADO_EMERGENCIA
    if estado_gas == ESTADO_ADVERTENCIA:
        return ESTADO_ADVERTENCIA
    if estado_temperatura == ESTADO_EMERGENCIA:
        return ESTADO_EMERGENCIA
    if estado_temperatura == ESTADO_ADVERTENCIA:
        return ESTADO_ADVERTENCIA
    return ESTADO_NORMAL


def obtener_estado_completo():
    return {
        "estado_global": obtener_estado_general(),
        "estado_puerta": estado_puerta,
        "estado_luces": estado_luces,
        "modo_iluminacion": modo_iluminacion,
        "estado_ventilador": estado_ventilador,
        "estado_alarma": estado_alarma,
        "estado_temperatura": estado_temperatura,
        "estado_gas": estado_gas,
    }


def mostrar_estado():
    e = obtener_estado_completo()
    print("\n" + "=" * 40)
    print("ESTADO DEL EDIFICIO")
    print("=" * 40)
    print(f"  Global:        {e['estado_global']}")
    print(f"  Puerta:        {e['estado_puerta']}")
    print(f"  Luces:         {e['estado_luces']} (modo: {e['modo_iluminacion']})")
    print(f"  Ventilador:    {e['estado_ventilador']}")
    print(f"  Alarma:        {e['estado_alarma']}")
    print(f"  Temperatura:   {e['estado_temperatura']}")
    print(f"  Gas:           {e['estado_gas']}")
    print("=" * 40)
