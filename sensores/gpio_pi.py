"""Apertura del gpiochip correcto en Raspberry Pi 3/4/5.

En Pi 3/4 el header de 40 pines suele ser gpiochip0 (pinctrl-bcm*).
En Pi 5 el RP1 aparece como gpiochip4 (pinctrl-rp1) o, en kernels
nuevos, como gpiochip0. RPi.GPIO no funciona en Pi 5; usar solo lgpio.

Override: export GPIOCHIP=4  (o 0) si hace falta forzar el chip.
"""
from __future__ import annotations

import os
from pathlib import Path

import lgpio

_LABEL_MARKERS = ("pinctrl-rp1", "pinctrl-bcm", "rp1")


def _leer_label(chip: int) -> str:
    for ruta in (
        Path(f"/sys/bus/gpio/devices/gpiochip{chip}/label"),
        Path(f"/sys/class/gpio/gpiochip{chip}/label"),
    ):
        try:
            return ruta.read_text(encoding="utf-8").strip().lower()
        except OSError:
            continue
    return ""


def detectar_gpiochip() -> int:
    forzado = os.getenv("GPIOCHIP")
    if forzado is not None and forzado.strip() != "":
        return int(forzado)

    candidatos: list[tuple[int, str]] = []
    for n in range(0, 10):
        if not Path(f"/dev/gpiochip{n}").exists():
            continue
        label = _leer_label(n)
        candidatos.append((n, label))
        if any(marca in label for marca in _LABEL_MARKERS):
            return n

    for n in (4, 0):
        if Path(f"/dev/gpiochip{n}").exists():
            return n

    disponibles = ", ".join(
        f"gpiochip{n}({label or '?'})" for n, label in candidatos
    ) or "ninguno"
    raise RuntimeError(
        f"No se encontro un gpiochip de la Raspberry Pi. "
        f"Disponibles: {disponibles}. Prueba GPIOCHIP=4 (Pi 5) o GPIOCHIP=0 (Pi 3)."
    )


def abrir_gpiochip():
    chip = detectar_gpiochip()
    handle = lgpio.gpiochip_open(chip)
    label = _leer_label(chip) or "?"
    print(f"[GPIO] Abierto /dev/gpiochip{chip} ({label})")
    return handle
