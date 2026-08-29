import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import config

# Verifica que los alias del frontend se traducen a los comandos canonicos
def test_aliases():
    resultados = []

    casos = [
        # (alias frontend, comando canonico esperado)
        ("LUCES_ON",          "ENCENDER_LUCES"),
        ("LUCES_OFF",         "APAGAR_LUCES"),
        ("LUCES_AUTO",        "MODO_AUTO"),
        ("LUCES_MANUAL",      "MODO_MANUAL"),
        ("VENTILADOR_ON",     "ACTIVAR_VENTILADOR"),
        ("VENTILADOR_OFF",    "DESACTIVAR_VENTILADOR"),
        ("RESET_EMERGENCIA",  "RESTABLECER"),
        # Comandos que ya coinciden entre frontend y backend
        ("ABRIR_PUERTA",      "ABRIR_PUERTA"),
        ("CERRAR_PUERTA",     "CERRAR_PUERTA"),
        ("SILENCIAR_ALARMA",  "SILENCIAR_ALARMA"),
        # Comando desconocido debe mantener su nombre
        ("COMANDO_DESCONOCIDO", "COMANDO_DESCONOCIDO"),
    ]

    for alias, esperado in casos:
        resultado = config.ALIASES_COMANDOS.get(alias, alias)
        ok = resultado == esperado
        resultados.append((alias, esperado, resultado, ok))
        print(f"  [{'PASS' if ok else 'FAIL'}] {alias:20} -> {resultado:20} (esperado: {esperado})")

    return all(r[3] for r in resultados)


if __name__ == "__main__":
    print("=" * 60)
    print("TEST: Traduccion de alias del frontend a comandos canonicos")
    print("=" * 60)
    ok = test_aliases()
    print("\n" + ("TODOS LOS DATOS DE COMANDOS OK" if ok else "HAY FALLOS EN LA TRADUCCION"))
