import time
import lgpio

GPIO = 27

h = lgpio.gpiochip_open(0)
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