import os

BROKER_HOST = "broker.emqx.io"
BROKER_PORT = 1883

# Topics MQTT
TOPICS = {
    "sensor_temperatura": "edificio/sensores/temperatura",
    "sensor_humedad":     "edificio/sensores/humedad",
    "sensor_gas":         "edificio/sensores/gas",
    "sensor_distancia":   "edificio/sensores/distancia",
    "sensor_luz":         "edificio/sensores/luz",
    "actuador_puerta":    "edificio/actuadores/puerta",
    "actuador_luces":     "edificio/actuadores/luces",
    "actuador_ventilador":"edificio/actuadores/ventilador",
    "actuador_alarma":    "edificio/actuadores/alarma",
    "estado_global":      "edificio/estado/global",
    "control_remoto":     "edificio/control/remoto",
    "control_actuadores": "edificio/control/actuadores",
    "arm64_resultados":   "edificio/arm64/resultados",
}

# 
TOPIC_WILDCARD = "edificio/#"

# Colecciones MongoDB
COLECCIONES = {
    "lecturas":     "sensor_readings",
    "eventos":      "events",
    "comandos":     "commands",
    "arm64":        "arm64_results",
    "estado_sistema":"system_status",
}

# Umbrales de sensores
UMBRAL_TEMP_ALTA = 30.0
UMBRAL_TEMP_EMERGENCIA = 35.0
UMBRAL_GAS_ALTO = 300.0
UMBRAL_GAS_EMERGENCIA = 400.0
UMBRAL_DISTANCIA_PUERTA = 30.0  # cm  si un objeto esta a menos de 30cm se abre la puerta
UMBRAL_LUZ_BAJA = 300  # valor del LDR por debajo del cual se encienden las luces

# Comandos del dashboard (payloads MQTT)
COMANDOS = {
    "ABRIR_PUERTA":         "ABRIR_PUERTA",
    "CERRAR_PUERTA":        "CERRAR_PUERTA",
    "ENCENDER_LUCES":       "ENCENDER_LUCES",
    "APAGAR_LUCES":         "APAGAR_LUCES",
    "MODO_AUTO":            "MODO_AUTO",
    "MODO_MANUAL":          "MODO_MANUAL",
    "ACTIVAR_VENTILADOR":   "ACTIVAR_VENTILADOR",
    "DESACTIVAR_VENTILADOR":"DESACTIVAR_VENTILADOR",
    "SILENCIAR_ALARMA":     "SILENCIAR_ALARMA",
    "RESTABLECER":          "RESTABLECER",
}

# Aliases: traduce los nombres que publica el dashboard (frontend MQTT WebSocket)
# a los comandos canonicos que ejecuta la state machine.
ALIASES_COMANDOS = {
    "LUCES_ON":          COMANDOS["ENCENDER_LUCES"],
    "LUCES_OFF":         COMANDOS["APAGAR_LUCES"],
    "LUCES_AUTO":        COMANDOS["MODO_AUTO"],
    "LUCES_MANUAL":      COMANDOS["MODO_MANUAL"],
    "VENTILADOR_ON":     COMANDOS["ACTIVAR_VENTILADOR"],
    "VENTILADOR_OFF":    COMANDOS["DESACTIVAR_VENTILADOR"],
    "RESET_EMERGENCIA":  COMANDOS["RESTABLECER"],
}

# Intervalo de lectura de sensores en segundos
INTERVALO_LECTURA = 5

# Intervalo para generar datos.txt para ARM64 (cada N ciclos / mín. 20 lecturas)
INTERVALO_ARM64 = 20

# Rutas del módulo ARM64
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ARM64_DIR = os.getenv("ARM64_DIR", os.path.join(_REPO_ROOT, "arm64"))
ARM64_BIN = os.getenv("ARM64_BIN", os.path.join(ARM64_DIR, "arm64_stats"))
ARM64_TIMEOUT = int(os.getenv("ARM64_TIMEOUT", "10"))

# Fuente de sensores: auto | archivos | sim
# auto = lee sensores/data/*.txt y si fallan usa simulacion
# archivos = lee sensores/data/*.txt y si fallan lanza error
# sim = genera datos aleatorios de sensores
SENSOR_SOURCE = os.getenv("SENSOR_SOURCE", "auto").strip().lower()
SENSORES_DATA_DIR = os.getenv(
    "SENSORES_DATA_DIR",
    os.path.join(_REPO_ROOT, "sensores", "data"),
)
