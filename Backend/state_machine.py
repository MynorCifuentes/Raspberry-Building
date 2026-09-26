from config import (
    UMBRAL_TEMP_ALTA, UMBRAL_TEMP_EMERGENCIA,
    UMBRAL_GAS_ALTO, UMBRAL_GAS_EMERGENCIA,
    UMBRAL_LUZ_BAJA,
    UMBRAL_DISTANCIA_PUERTA,
)

# Estados de alarmas
ESTADO_NORMAL = "NORMAL"
ESTADO_ADVERTENCIA = "ADVERTENCIA"
ESTADO_EMERGENCIA = "EMERGENCIA"

# Estados de subsistemas
estado_temperatura = ESTADO_NORMAL
estado_gas = ESTADO_NORMAL

# Latch de emergencia: no vuelve a NORMAL hasta RESTABLECER y gas seguro
emergencia_latched = False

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
alarma_silenciada = False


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
    """Gas critico => EMERGENCIA, alarma y apertura automatica de puerta.

    Maqueta (MQ-135 digital): 0=ok, 1=alto. Simulacion: umbrales en ppm.
    """
    global estado_gas, estado_alarma, emergencia_latched, alarma_silenciada

    estado_anterior = estado_gas

    if nivel_gas in (0, 1):
        gas_critico = nivel_gas == 1
        gas_advertencia = False
    else:
        gas_critico = nivel_gas >= UMBRAL_GAS_EMERGENCIA
        gas_advertencia = nivel_gas >= UMBRAL_GAS_ALTO

    if gas_critico:
        estado_gas = ESTADO_EMERGENCIA
        emergencia_latched = True
        if not alarma_silenciada:
            estado_alarma = "ON"
        abrir_puerta()
    elif gas_advertencia:
        estado_gas = ESTADO_ADVERTENCIA
        if not emergencia_latched:
            estado_alarma = "OFF"
            alarma_silenciada = False
    else:
        estado_gas = ESTADO_NORMAL
        if not emergencia_latched:
            estado_alarma = "OFF"
            alarma_silenciada = False

    cambio = estado_anterior != estado_gas

    if cambio:
        print(f"[STATE] Gas: {estado_anterior} -> {estado_gas} (nivel: {nivel_gas})")

    return cambio


def procesar_acceso(distancia):
    """En emergencia la puerta permanece abierta (evacuacion).
    Retorna True unicamente cuando ocurre una nueva apertura automatica
    por deteccion del sensor de proximidad (transicion CERRADA -> ABIERTA).
    """
    global estado_puerta

    if en_emergencia():
        estado_puerta = PUERTA_ABIERTA
        return False

    if distancia <= UMBRAL_DISTANCIA_PUERTA:
        if estado_puerta != PUERTA_ABIERTA:
            estado_puerta = PUERTA_ABIERTA
            print(f"[STATE] Puerta abierta por sensor de proximidad ({distancia} cm)")
            return True
    else:
        if estado_puerta != PUERTA_CERRADA:
            estado_puerta = PUERTA_CERRADA
            print(f"[STATE] Puerta cerrada automaticamente ({distancia} cm)")

    return False


def registrar_apertura_sensor(distancia=None):
    """Registra la apertura de la puerta por sensor si estaba cerrada."""
    global estado_puerta

    if en_emergencia():
        estado_puerta = PUERTA_ABIERTA
        return False

    if estado_puerta != PUERTA_ABIERTA:
        estado_puerta = PUERTA_ABIERTA
        dist_str = f" ({distancia} cm)" if distancia is not None else ""
        print(f"[STATE] Puerta abierta por sensor de proximidad{dist_str}")
        return True

    return False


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
    return True


def cerrar_puerta():
    global estado_puerta
    if en_emergencia():
        print("[STATE] No se puede cerrar la puerta en EMERGENCIA")
        return False
    estado_puerta = PUERTA_CERRADA
    print(f"[STATE] Puerta: {PUERTA_CERRADA}")
    return True


def silenciar_alarma():
    global estado_alarma, alarma_silenciada
    estado_alarma = "OFF"
    alarma_silenciada = True
    print("[STATE] Alarma silenciada")


def restablecer_estado():
    """Solo si el gas ya no esta en emergencia (requerimiento de seguridad)."""
    global estado_gas, estado_alarma, emergencia_latched, alarma_silenciada

    if estado_gas == ESTADO_EMERGENCIA:
        print("[STATE] No se puede restablecer: gas sigue por encima del umbral")
        return False

    emergencia_latched = False
    alarma_silenciada = False
    estado_alarma = "OFF"
    print("[STATE] Estado restablecido a NORMAL")
    return True


def en_emergencia():
    return emergencia_latched or estado_gas == ESTADO_EMERGENCIA


def obtener_estado_general():
    if en_emergencia():
        return ESTADO_EMERGENCIA
    if estado_gas == ESTADO_ADVERTENCIA:
        return ESTADO_ADVERTENCIA
    if estado_temperatura == ESTADO_EMERGENCIA:
        return ESTADO_EMERGENCIA
    if estado_temperatura == ESTADO_ADVERTENCIA:
        return ESTADO_ADVERTENCIA
    return ESTADO_NORMAL


def formato_luces():
    """Formato unificado ESTADO|MODO, igual al que publica el hardware
    (ej. 'ENCENDIDO|AUTO', 'APAGADO|MANUAL')."""
    modo = "AUTO" if modo_iluminacion == MODO_AUTOMATICO else "MANUAL"
    return f"{estado_luces}|{modo}"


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
        "emergencia_latched": emergencia_latched,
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
