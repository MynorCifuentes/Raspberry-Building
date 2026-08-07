ESTADO_NORMAL = "NORMAL"
ESTADO_ADVERTENCIA = "ADVERTENCIA"
ESTADO_EMERGENCIA = "EMERGENCIA"

estado_temperatura= ESTADO_NORMAL
estado_gas = ESTADO_NORMAL

UMBRAL_TEMP_ALTA = 30.0
UMBRAL_TEMP_EMERGENCIA = 35.0

UMBRAL_GAS_ALTO = 300.0
UMBRAL_GAS_EMERGENCIA = 400.0

    
def procesar_monitoreo_ambiental(temperatura, humedad):
    """Evalua las lecturas del DHT11/22."""

    global estado_temperatura

    estado_anterior = estado_temperatura

    print(
        f"Evaluando ambiente: {estado_temperatura} -> "
        f"Temp: {temperatura}°C, Hum: {humedad}%"
    )

    if temperatura >= UMBRAL_TEMP_EMERGENCIA:
        estado_temperatura = ESTADO_EMERGENCIA

    elif temperatura >= UMBRAL_TEMP_ALTA:
        estado_temperatura = ESTADO_ADVERTENCIA

    else:  estado_temperatura = ESTADO_NORMAL

    if estado_anterior != estado_temperatura:

        if estado_temperatura == ESTADO_EMERGENCIA:

            print("\n¡ALERTA! Cambio de estado: EMERGENCIA DE TEMPERATURA")
            print(
                f"Motivo: La temperatura actual es {temperatura}°C "
                f"y supera el límite crítico de "
                f"{UMBRAL_TEMP_EMERGENCIA}°C, activando ventilador."
            )

        elif estado_temperatura == ESTADO_ADVERTENCIA:

            print("\n¡ALERTA! Cambio de estado: ADVERTENCIA DE TEMPERATURA")
            print(
                f"Motivo: La temperatura actual es {temperatura}°C "
                f"y supera el límite seguro de "
                f"{UMBRAL_TEMP_ALTA}°C."
            )

        elif estado_temperatura == ESTADO_NORMAL:

            print("\n¡ALERTA! Cambio de estado: TEMPERATURA NORMAL")
            print(
                f"Motivo: La temperatura actual es {temperatura}°C "
                f"y está por debajo del límite seguro de "
                f"{UMBRAL_TEMP_ALTA}°C, apagando ventilador."
            )


def procesar_deteccion_gas(nivel_gas):
    """Evalua las lecturas del MQ-2/135."""

    global estado_gas

    estado_anterior = estado_gas

    print(
        f"Evaluando gas: {estado_gas} ->"
        f"Nivel: {nivel_gas}"
    )

    if nivel_gas >= UMBRAL_GAS_EMERGENCIA:
        estado_gas = ESTADO_EMERGENCIA

    elif nivel_gas >= UMBRAL_GAS_ALTO:
        estado_gas = ESTADO_ADVERTENCIA

    else:  estado_gas = ESTADO_NORMAL

    if estado_anterior != estado_gas:

        if estado_gas == ESTADO_EMERGENCIA:

            print("\n¡ALERTA! Cambio de estado: EMERGENCIA DE GAS")
            print(
                f"Motivo: Nivel de gas actual {nivel_gas} "
                f"supera el límite crítico de "
                f"{UMBRAL_GAS_EMERGENCIA}, "
                f"activando alarma y abriendo puerta."
            )

        elif estado_gas == ESTADO_ADVERTENCIA:

            print("\n¡ALERTA! Cambio de estado: ADVERTENCIA DE GAS")
            print(
                f"Motivo: Nivel de gas actual {nivel_gas} "
                f"supera el límite seguro de "
                f"{UMBRAL_GAS_ALTO}."
            )

        elif estado_gas == ESTADO_NORMAL:

            print("\n¡ALERTA! Cambio de estado: GAS NORMAL")
            print(
                f"Motivo: Nivel de gas actual {nivel_gas} "
                f"está por debajo del límite seguro de "
                f"{UMBRAL_GAS_ALTO}."
            )

def obtener_estado_general():
    if (
        estado_temperatura == ESTADO_EMERGENCIA
        or estado_gas == ESTADO_EMERGENCIA
    ):
        return ESTADO_EMERGENCIA

    if (
        estado_temperatura == ESTADO_ADVERTENCIA
        or estado_gas == ESTADO_ADVERTENCIA
    ):
        return ESTADO_ADVERTENCIA
    
    return ESTADO_NORMAL

def mostrar_estado_general():



    estado_general = obtener_estado_general()



    print("\n--------------------------------")

    print("ESTADO GENERAL DEL EDIFICIO")

    print("--------------------------------")

    print(f"Temperatura: {estado_temperatura}")

    print(f"Gas:         {estado_gas}")

    print(f"Estado:      {estado_general}")

    print("--------------------------------")


"""if __name__ == "__main__":



    print("--- INICIANDO SISTEMA DEL EDIFICIO ---")

    print(f"Temperatura inicial: {estado_temperatura}")

    print(f"Gas inicial: {estado_gas}")



    mostrar_estado_general()



    # 1. TODO NORMAL

    procesar_monitoreo_ambiental(25.0, 50.0)

    procesar_deteccion_gas(200.0)



    mostrar_estado_general()



    # 2. TEMPERATURA EN ADVERTENCIA

    procesar_monitoreo_ambiental(32.0, 45.0)

    procesar_deteccion_gas(250.0)



    mostrar_estado_general()



    # 3. GAS EN ADVERTENCIA

    procesar_monitoreo_ambiental(25.0, 50.0)

    procesar_deteccion_gas(350.0)



    mostrar_estado_general()



    # 4. TEMPERATURA Y GAS EN EMERGENCIA

    procesar_monitoreo_ambiental(45.0, 40.0)

    procesar_deteccion_gas(500.0)



    mostrar_estado_general()



    # 5. TEMPERATURA VUELVE A NORMAL PERO GAS SIGUE EN EMERGENCIA

    procesar_monitoreo_ambiental(22.0, 40.0)



    mostrar_estado_general()



    # 6. GAS VUELVE A NORMAL

    procesar_deteccion_gas(100.0)



    mostrar_estado_general()"""

