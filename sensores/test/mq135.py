import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lgpio
from gpio_pi import abrir_gpiochip

GPIO = 27

h = abrir_gpiochip()
lgpio.gpio_claim_input(h, GPIO)

try:
    while True:
        estado = lgpio.gpio_read(h, GPIO)

        if estado == 0:
            print("gas por encima del umbral")
        else:
            print("gas por debajo del umbral")

        time.sleep(1)

except KeyboardInterrupt:
    print("\nprograma detenido")

finally:
    lgpio.gpiochip_close(h)
