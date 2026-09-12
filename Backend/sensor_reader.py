"""Lectura de sensores para el Backend.

Fuentes (env SENSOR_SOURCE):
  - auto     : intenta archivos de sensores/; si fallan, simula
  - archivos : solo sensores/data/*.txt (generados por sensores/main.py)
  - sim      : valores random (modo demo sin hardware)

En la Pi 5: deja corriendo sensores/main.py para que regenere los .txt.
El hardware publica sensores por MQTT; el Backend guarda en Mongo
y solo publica sensores si la fuente es simulacion.
"""
from __future__ import annotations

import random
from pathlib import Path

from config import (
    SENSOR_SOURCE,
    SENSORES_DATA_DIR,
    UMBRAL_GAS_EMERGENCIA,
    UMBRAL_LUZ_BAJA,
)


def simular_sensores() -> dict:
    return {
        "temperatura": round(random.uniform(20.0, 40.0), 1),
        "humedad": round(random.uniform(30.0, 80.0), 1),
        "gas": round(random.uniform(100.0, 500.0), 1),
        "distancia": round(random.uniform(5.0, 100.0), 1),
        "luz": round(random.uniform(100.0, 800.0), 1),
        "fuente": "sim",
    }


def _ultima_linea_numerica(ruta: Path) -> float | None:
    if not ruta.is_file():
        return None
    try:
        texto = ruta.read_text(encoding="utf-8")
    except OSError:
        return None

    for linea in reversed(texto.splitlines()):
        linea = linea.strip()
        if not linea or linea == "$":
            continue
        try:
            return float(linea)
        except ValueError:
            continue
    return None


def _map_gas(valor: float) -> float:
    """sensores/ escribe 0=ok, 1=alto; Backend usa umbrales analogicos."""
    if valor in (0.0, 1.0):
        return float(UMBRAL_GAS_EMERGENCIA + 50) if valor >= 1.0 else 100.0
    return valor


def _map_luz(valor: float) -> float:
    """sensores/ escribe 0=oscuro (luces ON), 1=claro; Backend usa umbral LDR."""
    if valor in (0.0, 1.0):
        return 100.0 if valor == 0.0 else float(UMBRAL_LUZ_BAJA + 200)
    return valor


def leer_desde_archivos(data_dir: Path | None = None) -> dict | None:
    base = Path(data_dir or SENSORES_DATA_DIR)
    archivos = {
        "temperatura": base / "temperatura.txt",
        "humedad": base / "humedad.txt",
        "gas": base / "gas.txt",
        "distancia": base / "distancia.txt",
        "luz": base / "luz.txt",
    }

    crudos = {k: _ultima_linea_numerica(p) for k, p in archivos.items()}
    if any(v is None for v in crudos.values()):
        faltan = [k for k, v in crudos.items() if v is None]
        print(f"[SENSORES] Archivos incompletos o vacios: {faltan} en {base}")
        return None

    return {
        "temperatura": round(crudos["temperatura"], 1),
        "humedad": round(crudos["humedad"], 1),
        "gas": round(_map_gas(crudos["gas"]), 1),
        "distancia": round(crudos["distancia"], 1),
        "luz": round(_map_luz(crudos["luz"]), 1),
        "fuente": "archivos",
    }


class SensorReader:
    def __init__(self, source: str | None = None):
        self.source = (source or SENSOR_SOURCE).strip().lower()
        self._aviso_fallback = False

    def leer(self) -> dict:
        if self.source == "sim":
            return simular_sensores()

        if self.source in ("archivos", "auto"):
            lectura = leer_desde_archivos()
            if lectura is not None:
                return lectura
            if self.source == "archivos":
                raise FileNotFoundError(
                    f"No se pudieron leer sensores desde {SENSORES_DATA_DIR}. "
                    "Ejecuta sensores/main.py en la Pi o usa SENSOR_SOURCE=sim."
                )
            if not self._aviso_fallback:
                print("[SENSORES] Sin archivos validos; usando simulacion (SENSOR_SOURCE=auto)")
                self._aviso_fallback = True
            return simular_sensores()

        print(f"[SENSORES] Fuente desconocida '{self.source}', usando sim")
        return simular_sensores()
