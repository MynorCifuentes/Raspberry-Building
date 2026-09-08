"""Puente Python <-> binario ARM64 (datos.txt -> arm64_stats -> resultado.txt).

Pensado para ejecutarse en Raspberry Pi 5 (Linux aarch64).
Compilar antes: cd arm64 && make
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from config import ARM64_DIR, ARM64_BIN, ARM64_TIMEOUT, INTERVALO_ARM64


class Arm64Handler:
    def __init__(self, work_dir: Path | None = None, binary: Path | None = None):
        self.work_dir = Path(work_dir or ARM64_DIR)
        self.binary = Path(binary or ARM64_BIN)
        self.datos_path = self.work_dir / "datos.txt"
        self.resultado_path = self.work_dir / "resultado.txt"
        self._temperaturas: list[int] = []

    def agregar_temperatura(self, temperatura) -> None:
        """Acumula temperatura como entero (requerimiento: sin flotantes en ARM64)."""
        if temperatura is None:
            return
        self._temperaturas.append(int(round(float(temperatura))))

    def cantidad(self) -> int:
        return len(self._temperaturas)

    def listo(self, minimo: int | None = None) -> bool:
        return self.cantidad() >= (minimo if minimo is not None else INTERVALO_ARM64)

    def escribir_datos(self) -> Path:
        self.work_dir.mkdir(parents=True, exist_ok=True)
        lineas = [str(t) for t in self._temperaturas]
        contenido = "\n".join(lineas) + "\n$\n"
        self.datos_path.write_text(contenido, encoding="utf-8")
        print(
            f"[ARM64] datos.txt escrito ({len(self._temperaturas)} lecturas) "
            f"-> {self.datos_path}"
        )
        return self.datos_path

    def ejecutar_binario(self) -> None:
        if not self.binary.is_file():
            raise FileNotFoundError(
                f"No se encontro el binario {self.binary}. "
                f"En la Pi 5 ejecuta: cd arm64 && make"
            )
        if not os.access(self.binary, os.X_OK):
            raise PermissionError(f"El binario no es ejecutable: {self.binary}")

        resultado = subprocess.run(
            [str(self.binary)],
            cwd=str(self.work_dir),
            capture_output=True,
            text=True,
            timeout=ARM64_TIMEOUT,
        )
        if resultado.returncode != 0:
            raise RuntimeError(
                f"arm64_stats salio con codigo {resultado.returncode}. "
                f"stderr: {resultado.stderr.strip()}"
            )

    def parsear_resultado(self) -> dict:
        if not self.resultado_path.is_file():
            raise FileNotFoundError(f"No se genero {self.resultado_path}")

        texto = self.resultado_path.read_text(encoding="utf-8")
        valores = {}
        for linea in texto.splitlines():
            linea = linea.strip()
            if not linea or "=" not in linea:
                continue
            clave, crudo = linea.split("=", 1)
            clave = clave.strip().upper().replace("MÁX", "MAX")
            try:
                valores[clave] = int(crudo.strip())
            except ValueError:
                continue

        requerido = ("MAX", "MIN", "AVG", "COUNT")
        faltantes = [k for k in requerido if k not in valores]
        if faltantes:
            raise ValueError(
                f"resultado.txt incompleto, faltan: {faltantes}. Contenido:\n{texto}"
            )

        return {
            "maximo": valores["MAX"],
            "minimo": valores["MIN"],
            "promedio": valores["AVG"],
            "cantidad": valores["COUNT"],
        }

    def procesar(self) -> dict | None:
        """Escribe datos, ejecuta ARM64, parsea y limpia el buffer de temperaturas."""
        if not self.listo():
            return None

        self.escribir_datos()
        self.ejecutar_binario()
        resultado = self.parsear_resultado()
        self._temperaturas.clear()
        print(
            f"[ARM64] OK MAX={resultado['maximo']} MIN={resultado['minimo']} "
            f"AVG={resultado['promedio']} COUNT={resultado['cantidad']}"
        )
        return resultado
