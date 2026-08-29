import time
import lgpio

TRIG = 23
ECHO = 24

h = lgpio.gpiochip_open(0)

lgpio.gpio_claim_output(h, TRIG, 0)
lgpio.gpio_claim_input(h, ECHO)

try:
    while True:
        # aserguramos que trig esta en low
        lgpio.gpio_write(h, TRIG, 0)
        time.sleep(0.1)

        #pulso de 10 microsegundos
        lgpio.gpio_write(h, TRIG, 1)
        time.sleep(0.000010)
        lgpio.gpio_write(h, TRIG, 0)

        #espera a que echo pase a high
        timeout = time.time() + 0.1

        while lgpio.gpio_read(h, ECHO) == 0:
            if time.time() > timeout:
                print("Timeout esperando ECHO")
                break

        inicio = time.time()

        #esperar a que echo vuelva a low
        timeout = time.time() + 0.1
        
        while lgpio.gpio_read(h, ECHO) == 1:
            if time.time() > timeout:
                print("Timeout esperando fin de echo")
                break

        fin = time.time()

        duracion = fin - inicio

        #velocidad del sonido ~ 343 m/s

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