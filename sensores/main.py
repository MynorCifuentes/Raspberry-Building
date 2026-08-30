from RPLCD.i2c import CharLCD
import time
import adafruit_dht
import board
import lgpio
import RPi.GPIO as GPIO

from pathlib import Path

#PINES
LDR = 17
PIN_LUCES = 16
PIN_VENTILADOR = 20
PIN_PUERTA = 21

#HC-SR04
TRIG = 23
ECHO = 24

try:
    h = lgpio.gpiochip_open(0)
    lgpio.gpio_claim_output(h, TRIG, 0)
    lgpio.gpio_claim_input(h, ECHO)
except Exception as e:
    print(e)

#MQ135
MQ135 = 27

#DHT22
dht = adafruit_dht.DHT22(board.D4, use_pulseio=False)

#CONFIGURACION GPIO
GPIO.setup(LDR, GPIO.IN)
GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)
GPIO.setup(MQ135, GPIO.IN)

lcd = CharLCD(
    i2c_expander='PCF8574',
    address=0x27,
    port=1,
    cols=16,
    rows=2
)

lista_temperatura = []
lista_humedad = []
lista_luz = []
lista_gas = []
lista_distancia = []

lista_data = []

c = 0
c_lcd = 0
c_puerta = 0

modo_luces = "AUTO"

temperatura = 0
humedad = 0

estado_edificio = "NORMAL"

puerta_abierta = False

temperatura_alta = False
humedad_alta = False
gas_alto = False

ABRIR = 90
CERRAR = 180

lcd.clear()
lcd.cursor_pos = (0,0)
lcd.write_string("Inicializando")
lcd.cursor_pos = (1,0)
lcd.write_string("sensores...")
time.sleep(2)

lcd.cursor_pos = (0,0)
lcd.write_string("Sensores listos")
lcd.cursor_pos = (1,0)
lcd.write_string("tomando datos...")
time.sleep(2)

def mostrar_lcd(linea1, linea2):
    lcd.cursor_pos = (0,0)
    lcd.write_string(linea1.ljust(16)[:16])

    lcd.cursor_pos = (1,0)
    lcd.write_string(linea2.ljust(16)[:16])

def mover_puerta(angulo):
    pulso = 500 + (angulo / 180) * 2000
    frecuencia = 50
    ciclo = int(pulso * 1000)

    lgpio.tx_pwm(h, PIN_PUERTA, frecuencia, (pulso / 20000) * 100)
    time.sleep(0.5)
    lgpio.tx_pwm(h, PIN_PUERTA, 0, 0)

try:
    while True:

        #DHT22--------------------------------
        try:
            temperatura = dht.temperature
            humedad = dht.humidity

            if temperatura != None:
                if temperatura > 30.0 or humedad > 70:
                    lgpio.gpio_write(h, PIN_VENTILADOR, 1)

                    if temperatura > 30.0:
                        temperatura_alta = True

                    if humedad > 70.0:
                        humedad_alta = True

                elif temperatura < 28.0 or humedad < 60:
                    lgpio.gpio_write(h, PIN_VENTILADOR, 0)
                    temperatura_alta = False

                    if temperatura < 28.0:
                        temperatura_alta = False

                    if humedad < 60:
                        humedad_alta = False

        except RuntimeError as e:
            continue

        #LDR---------------------------------

        if modo_luces == "AUTO":
            if GPIO.input(LDR) == 1:
                luz = 0
                lgpio.gpio_write(h, PIN_LUCES, 1)
            else:
                luz = 1
                lgpio.gpio_write(h, PIN_LUCES, 0)
        else:
            print("Modo luces manuales")
            

        #MQ135---------------------------
        if GPIO.input(MQ135):
            gas = 0
            gas_alto = False
        else:
            gas = 1
            gas_alto = True

        #HC-SR04----------------------------
        lgpio.gpio_write(h, TRIG, 0)
        time.sleep(0.1)

        lgpio.gpio_write(h, TRIG, 1)
        time.sleep(0.000010)
        lgpio.gpio_write(h, TRIG, 0)

        timeout = time.time() + 0.1

        while lgpio.gpio_read(h, ECHO) == 0:
            if time.time() > timeout:
                #print("Timeout esperando ECHO")
                break

        inicio = time.time()

        timeout = time.time() + 0.1
        
        while lgpio.gpio_read(h, ECHO) == 1:
            if time.time() > timeout:
                #print("Timeout esperando fin de echo")
                break

        fin = time.time()

        duracion = fin - inicio
        distancia = (duracion * 34300) / 2

        if estado_edificio != "EMERGENCIA":
            if distancia < 2.00 or distancia > 20.00:
                if puerta_abierta:
                    if c_puerta == 3:
                        puerta_abierta = False
                        c_puerta = 0
                        mover_puerta(CERRAR)
                    else:
                        c_puerta += 1

            elif distancia > 7.00 and distancia < 115.00:
            
                if puerta_abierta == False:
                    puerta_abierta = True
                    mover_puerta(ABRIR)

        else:
            if puerta_abierta == False:
                puerta_abierta = True
                mover_puerta(ABRIR)



        if temperatura != None:
            lista_temperatura.append(temperatura)
        else:
            lista_temperatura.append(0.0)

        if humedad != None:
            lista_humedad.append(humedad)
        else:
            lista_temperatura.append(0.0)
        
        lista_luz.append(luz)
        lista_gas.append(gas)
        lista_distancia.append(distancia)

        #lista_data.append(int(temperatura), int(humedad), time.localtime())

        if temperatura_alta or humedad_alta:
            estado_edificio = "ADVERTENCIA"
        elif gas_alto:
            estado_edificio = "EMERGENCIA"
            
        else:
            estado_edificio = "NORMAL"


        #IMPRIMIENDOS DATOS EN LA PANTALLA
        match c_lcd:
            case 0|1:
                if temperatura != None:
                    mostrar_lcd(f"TEMP.: {temperatura:.1f} *C", f"HUMEDAD: {humedad:.1f} %")

                c_lcd += 1

            case 2|3:
                if gas == 0:
                    mostrar_lcd(f"- NIVEL DE GAS -", f"ACEPTABLE")
                else:
                    mostrar_lcd(f"- NIVEL DE GAS -", f"NIVEL ALTO")

                c_lcd += 1

            case 4|5:
                mostrar_lcd(f"-- DISTANCIA --", f"{distancia:.1f} CM")

                c_lcd += 1

            case 6|7:
                texto1 = ""
                texto2 = ""

                if luz == 0:
                    texto1 = "LUCES: ON"
                else:
                    texto1 = "LUCES: OFF"

            
                mostrar_lcd(f"{texto1}", f"ESTADO: AUTO")

                c_lcd += 1

            case 8|9:
                if puerta_abierta:
                    mostrar_lcd(f"ESTADO PUERTA:", "ABIERTA")
                else:
                    mostrar_lcd(f"ESTADO PUERTA:", "CERRADA")

                c_lcd += 1

            case 10|11:
                mostrar_lcd(f"ESTADO EDIFICIO:", f"{estado_edificio}")

                c_lcd += 1

            case 12|13:
                c_lcd = 0
                

        #SE GENERAN LOS ARCHIVOS CON LAS LECTURAS CADA 60 SEGUNDOS
        if c == 60:
            c =  0
            
            RELATIVE_DIR = Path(__file__).resolve().parent

            ruta_datos = RELATIVE_DIR / "data" / "datos.txt"
            ruta_temperatura = RELATIVE_DIR / "data" / "temperatura.txt"
            ruta_humedad = RELATIVE_DIR / "data" / "humedad.txt"
            ruta_luz = RELATIVE_DIR / "data" / "luz.txt"
            ruta_gas = RELATIVE_DIR / "data" / "gas.txt"
            ruta_distancia = RELATIVE_DIR / "data" / "proximidad.txt"

            #TEMPERATURA-----------------------------------------------
            with open(ruta_temperatura, "w",  encoding="utf-8") as f:
                for t in lista_temperatura:
                    f.write(str(t) + "\n")
                    
                lista_temperatura.clear()
                f.write("$")
                print("\n", ruta_temperatura, " generado")

            #HUMEDAD-----------------------------------------------
            with open(ruta_humedad, "w",  encoding="utf-8") as f:
                for x in lista_humedad:
                    f.write(str(x) + "\n")
                    
                lista_humedad.clear()
                f.write("$")
                print(ruta_humedad, " generado")

            #GAS---------------------------------------------
            with open(ruta_gas, "w",  encoding="utf-8") as f:
                for g in lista_gas:
                    f.write(str(g) + "\n")
                    
                lista_gas.clear()
                f.write("$")
                print(ruta_gas, " generado")
                
            #LUZ-------------------------------------------------
            with open(ruta_luz, "w",  encoding="utf-8") as f:
                for l in lista_luz:
                    f.write(str(l) + "\n")
                    
                lista_luz.clear()
                f.write("$")
                print( ruta_luz, " generado")
           
            #DISTANCIA---------------------------------------------
            with open(ruta_distancia, "w",  encoding="utf-8") as f:
                for d in lista_distancia:
                    f.write(str(d) + "\n")
                    
                lista_distancia.clear()
                f.write("$")
                print(ruta_distancia, " generado")

            print("-"*50)
        else:
            c += 1
            print("#", end="", flush=True)
        
        time.sleep(1)
    
except KeyboardInterrupt:
    print("\nPrograma finalizado por el usuario")

finally:
    GPIO.cleanup()
    dht.exit()
    lcd.clear()
    lcd.close()

    lgpio.gpio_write(h, PIN_VENTILADOR, 0)
    lgpio.gpio_write(h, PIN_LUCES, 0)
    mover_puerta(180)
    time.sleep(2)
