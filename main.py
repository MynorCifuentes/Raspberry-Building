#!/usr/bin/env python3
"""Lanzador del edificio inteligente (raiz del repo).

No mezcla logica: solo arranca los procesos de cada modulo.

Uso en la Raspberry Pi 5 (con venv activo):
  python3 main.py                 # Backend + Frontend (seguro sin hardware)
  python3 main.py --with-sensores # + sensores/main.py (cuando haya GPIO)
  python3 main.py --only backend  # solo un modulo
  python3 main.py --only frontend
  python3 main.py --only sensores

Ctrl+C detiene todos los procesos hijos.
"""
from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable

SERVICIOS = {
    "backend": {
        "cwd": ROOT / "Backend",
        "argv": [PYTHON, "main.py"],
        "nombre": "Backend (MQTT + Mongo + ARM64)",
    },
    "frontend": {
        "cwd": ROOT / "Frontend",
        "argv": [PYTHON, "app.py"],
        "nombre": "Frontend (dashboard Flask)",
    },
    "sensores": {
        "cwd": ROOT / "sensores",
        "argv": [PYTHON, "main.py"],
        "nombre": "Sensores (GPIO / LCD)",
    },
}


def parse_args():
    p = argparse.ArgumentParser(description="Lanza los modulos del edificio IoT")
    p.add_argument(
        "--with-sensores",
        action="store_true",
        help="Tambien arranca sensores/main.py (requiere GPIO en la Pi)",
    )
    p.add_argument(
        "--only",
        choices=sorted(SERVICIOS.keys()),
        help="Arranca un solo modulo",
    )
    return p.parse_args()


def elegir_modulos(args) -> list[str]:
    if args.only:
        return [args.only]
    mods = ["backend", "frontend"]
    if args.with_sensores:
        mods.append("sensores")
    return mods


def main() -> int:
    args = parse_args()
    modulos = elegir_modulos(args)
    procesos: list[tuple[str, subprocess.Popen]] = []

    print("=" * 50)
    print(" Edificio Inteligente IoT — lanzador")
    print("=" * 50)
    print(f" Python: {PYTHON}")
    print(f" Repo:   {ROOT}")
    print(f" Mods:   {', '.join(modulos)}")
    if "sensores" not in modulos:
        print(" (sin sensores: Backend usara data/*.txt o simulacion)")
    print("=" * 50)

    try:
        for key in modulos:
            cfg = SERVICIOS[key]
            if not (cfg["cwd"] / cfg["argv"][1]).is_file():
                print(f"[ERROR] No existe {cfg['cwd'] / cfg['argv'][1]}")
                return 1
            print(f"[START] {cfg['nombre']} ...")
            env = os.environ.copy()
            # Asegura imports relativos al modulo
            env["PYTHONUNBUFFERED"] = "1"
            proc = subprocess.Popen(
                cfg["argv"],
                cwd=str(cfg["cwd"]),
                env=env,
            )
            procesos.append((key, proc))
            time.sleep(0.8)

        print("\nTodo lanzado. Ctrl+C para detener.\n")
        if "frontend" in modulos:
            port = os.getenv("FLASK_PORT", "5000")
            print(f"Dashboard: http://<IP-de-la-Pi>:{port}/\n")

        # Esperar a que cualquiera termine o a Ctrl+C
        while True:
            for key, proc in procesos:
                code = proc.poll()
                if code is not None:
                    print(f"\n[EXIT] {key} termino con codigo {code}")
                    raise KeyboardInterrupt
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\n[STOP] Deteniendo procesos...")
    finally:
        for key, proc in reversed(procesos):
            if proc.poll() is None:
                print(f"[STOP] {key} (pid {proc.pid})")
                proc.send_signal(signal.SIGTERM)
        # Dar tiempo a apagado limpio
        deadline = time.time() + 5
        for key, proc in procesos:
            remaining = max(0, deadline - time.time())
            try:
                proc.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                print(f"[KILL] {key}")
                proc.kill()
        print("[STOP] Listo.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
