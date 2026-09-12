import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lgpio
from gpio_pi import abrir_gpiochip

GPIO = 27

h = abrir_gpiochip()
lgpio.gpio_claim_input(h, GPIO, lgpio.SET_PULL_UP)

print("Deten sensores/main.py antes de este test (el pin no se comparte).")
print("En aire limpio GPIO27 debe ser 1. Si se queda en 0, gira el")
print("potenciometro del MQ-135 hasta que el LED D0 del modulo se apague.")
print()

try:
    while True:
        estado = lgpio.gpio_read(h, GPIO)

        if estado == 0:
            print(f"GPIO27={estado}  gas por encima del umbral")
        else:
            print(f"GPIO27={estado}  gas por debajo del umbral")

        time.sleep(1)

except KeyboardInterrupt:
    print("\nprograma detenido")

finally:
    lgpio.gpiochip_close(h)
