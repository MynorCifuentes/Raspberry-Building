import time
import lgpio

CHIP = 0
GPIO = 17

h = lgpio.gpiochip_open(CHIP)
lgpio.gpio_claim_input(h, GPIO)

try:
    while True:
        estado = lgpio.gpio_read(h, GPIO)

        if estado == 1:
            print("oscuridad")
        else:
            print("luz")

        time.sleep(0.1)

except KeyboardInterrupt:
    print("\nPrograma detenido")

finally:
    lgpio.gpiochip_close(h)