import time
import board
import adafruit_dht

# use_pulseio=False: bitbang; PulseIn no es fiable en Raspberry Pi 5
dht = adafruit_dht.DHT22(board.D4, use_pulseio=False)

while True:
    try:

        temperatura = dht.temperature
        humedad = dht.humidity

        print(f"Temperatura: {temperatura:.1f} C")
        print(f"Humedad:  {humedad:.1f} %")
        print("-------------------")
    
    except RuntimeError as error:
        print("Lectura fallida, reintentando")

    time.sleep(3)