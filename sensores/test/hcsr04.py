import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lgpio
from gpio_pi import abrir_gpiochip

TRIG = 23
ECHO = 24

h = abrir_gpiochip()

lgpio.gpio_claim_output(h, TRIG, 0)
lgpio.gpio_claim_input(h, ECHO)

try:
    while True:
        lgpio.gpio_write(h, TRIG, 0)
        time.sleep(0.1)

        lgpio.gpio_write(h, TRIG, 1)
        time.sleep(0.000010)
        lgpio.gpio_write(h, TRIG, 0)

        timeout = time.time() + 0.1

        while lgpio.gpio_read(h, ECHO) == 0:
            if time.time() > timeout:
                print("Timeout esperando ECHO")
                break

        inicio = time.time()

        timeout = time.time() + 0.1

        while lgpio.gpio_read(h, ECHO) == 1:
            if time.time() > timeout:
                print("Timeout esperando fin de echo")
                break

        fin = time.time()

        duracion = fin - inicio
        distancia = (duracion * 34300) / 2

        if 2 <= distancia <= 400:
            print(f"Distancia: {distancia:.2f}  cm")
        else:
            print("lectura fuera de rango")

        time.sleep(1)

except KeyboardInterrupt:
    print("\nprograma detenido")

finally:
    lgpio.gpiochip_close(h)
