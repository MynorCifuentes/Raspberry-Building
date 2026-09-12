from RPLCD.i2c import CharLCD
import time
from datetime import datetime
import adafruit_dht
import board
import lgpio

from pathlib import Path

from gpio_pi import abrir_gpiochip
from mqtt_publisher import MqttPublisher

#PINES
LDR = 17
PIN_LUCES = 16
PIN_VENTILADOR = 20
PIN_PUERTA = 21

PIN_BUZZER = 12

#LED INDICADORES DE ESTADO
PIN_LED_VERDE = 25
PIN_LED_AMARILLO = 8
PIN_LED_ROJO = 7

PIN_INDICADOR_PUERTA = 11    
PIN_INDICADOR_VENTILADOR = 18

#PINES BOTONES
BTN_PUERTA = 6
BTN_MODO_ILUMINACION = 13
BTN_SILENCIAR_BUZZER = 19
BTN_REESTABLECER_ALERTA = 26
BTN_TOOGLE_LUCES_MANUAL = 5

#HC-SR04
TRIG = 23
ECHO = 24


h = abrir_gpiochip()

#MQ135
MQ135 = 27

PINES_SALIDA = (
    TRIG,
    PIN_LUCES,
    PIN_VENTILADOR,
    PIN_PUERTA,
    PIN_BUZZER,
    PIN_LED_VERDE,
    PIN_LED_AMARILLO,
    PIN_LED_ROJO,
    PIN_INDICADOR_PUERTA,
    PIN_INDICADOR_VENTILADOR,
)
PINES_ENTRADA = (ECHO, LDR)

for pin in PINES_SALIDA:
    lgpio.gpio_claim_output(h, pin, 0)
for pin in PINES_ENTRADA:
    lgpio.gpio_claim_input(h, pin)
# DO del MQ-135 es open-collector en muchos modulos; sin pull-up el pin
# flota en LOW y el edificio entra en emergencia al encender.
lgpio.gpio_claim_input(h, MQ135, lgpio.SET_PULL_UP)

#DHT22 (use_pulseio=False: bitbang; PulseIn no es fiable en Pi 5)
dht = adafruit_dht.DHT22(board.D4, use_pulseio=False)

try:
    lcd = CharLCD(
        i2c_expander='PCF8574',
        address=0x27,
        port=1,
        cols=16,
        rows=2
    )
except Exception as exc:
    print("[LCD] No se pudo abrir I2C 0x27.")
    print("[LCD] En la Pi 5: sudo raspi-config -> Interface Options -> I2C")
    print(f"[LCD] Detalle: {exc}")
    raise

lista_temperatura = []
lista_humedad = []
lista_luz = []
lista_gas = []
lista_distancia = []
lista_data = []
lista_evento_puerta = []

c = 0
c_lcd = 0
c_puerta = 0
c_data = 0

modo_luces = "AUTO"
modo_emergencia = False
luces_on = False
buzzer_enable = True
ventilador_manual = None  # None = lo decide la temperatura

temperatura = 0
humedad = 0
luz = 1
gas = 0

estado_edificio = "NORMAL"

puerta_abierta = False
ventilador_activo = False

temperatura_alta = False
humedad_alta = False
gas_alto = False

# LOW = gas alto. El modulo calienta en LOW; no latchar con 1 lectura.
MQ135_CALENTAMIENTO_S = 60
MQ135_CONFIRMAR = 5
mq135_listo_desde = time.time() + MQ135_CALENTAMIENTO_S
mq135_avisado = False
gas_bajo_seguidas = 0

ABRIR = 90
CERRAR = 180
DELAY_PUERTA = 2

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

    if angulo == ABRIR:
        lista_evento_puerta.append(["OPEN" , datetime.now()])
    elif angulo == CERRAR:
        lista_evento_puerta.append(["CLOSE" , datetime.now()])


def set_puerta(abierta: bool) -> None:
    global puerta_abierta
    if abierta == puerta_abierta:
        return
    if not abierta and modo_emergencia:
        print("[PUERTA] No se puede cerrar en EMERGENCIA")
        return
    puerta_abierta = abierta
    lgpio.gpio_write(h, PIN_INDICADOR_PUERTA, 1 if abierta else 0)
    mover_puerta(ABRIR if abierta else CERRAR)


ALIASES_COMANDOS = {
    "LUCES_ON": "ENCENDER_LUCES",
    "LUCES_OFF": "APAGAR_LUCES",
    "LUCES_AUTO": "MODO_AUTO",
    "LUCES_MANUAL": "MODO_MANUAL",
    "VENTILADOR_ON": "ACTIVAR_VENTILADOR",
    "VENTILADOR_OFF": "DESACTIVAR_VENTILADOR",
    "RESET_EMERGENCIA": "RESTABLECER",
}

_ultimo_cmd = ["", 0.0]


def aplicar_comando(payload: str) -> None:
    global modo_luces, luces_on, buzzer_enable, modo_emergencia
    global ventilador_activo, ventilador_manual

    comando = ALIASES_COMANDOS.get(payload.strip(), payload.strip())
    ahora = time.time()
    if comando == _ultimo_cmd[0] and ahora - _ultimo_cmd[1] < 1.0:
        return
    _ultimo_cmd[0] = comando
    _ultimo_cmd[1] = ahora
    print(f"[MQTT] Comando fisico: {comando}")

    if comando == "ABRIR_PUERTA":
        set_puerta(True)
    elif comando == "CERRAR_PUERTA":
        set_puerta(False)
    elif comando == "ENCENDER_LUCES":
        modo_luces = "MANUAL"
        luces_on = True
    elif comando == "APAGAR_LUCES":
        modo_luces = "MANUAL"
        luces_on = False
    elif comando == "MODO_AUTO":
        modo_luces = "AUTO"
    elif comando == "MODO_MANUAL":
        modo_luces = "MANUAL"
    elif comando == "ACTIVAR_VENTILADOR":
        ventilador_manual = True
        ventilador_activo = True
        lgpio.gpio_write(h, PIN_VENTILADOR, 1)
        lgpio.gpio_write(h, PIN_INDICADOR_VENTILADOR, 1)
    elif comando == "DESACTIVAR_VENTILADOR":
        ventilador_manual = False
        ventilador_activo = False
        lgpio.gpio_write(h, PIN_VENTILADOR, 0)
        lgpio.gpio_write(h, PIN_INDICADOR_VENTILADOR, 0)
    elif comando == "SILENCIAR_ALARMA":
        buzzer_enable = False
        lgpio.gpio_write(h, PIN_BUZZER, 0)
    elif comando == "RESTABLECER":
        if gas_alto:
            print("[MQTT] No se puede restablecer: gas/humo sigue alto")
        else:
            modo_emergencia = False
            buzzer_enable = True
            ventilador_manual = None
            print("[MQTT] Emergencia restablecida")
    else:
        print(f"[MQTT] Comando desconocido: {comando}")


#DEBOUNCE DE 200ms
DEBOUNCE = 0.2

#FUNCIONES DE BOTONES

ultimo = {
    BTN_PUERTA: 0,
    BTN_MODO_ILUMINACION: 0,
    BTN_SILENCIAR_BUZZER: 0,
    BTN_REESTABLECER_ALERTA: 0,
    BTN_TOOGLE_LUCES_MANUAL: 0
}
        
def boton1(chip, gpio, nivel, tiempo):
    global puerta_abierta
    ahora = time.time()

    if ahora - ultimo[BTN_PUERTA] >= DEBOUNCE:

        if puerta_abierta == False:
            set_puerta(True)

        ultimo[BTN_PUERTA] = ahora

        
def boton2(chip, gpio, nivel, tiempo):
    global modo_luces
    ahora = time.time()

    if ahora - ultimo[BTN_MODO_ILUMINACION] >= DEBOUNCE:
        if modo_luces == "AUTO":
            modo_luces = "MANUAL"
        elif modo_luces == "MANUAL":
            modo_luces = "AUTO"

        ultimo[BTN_MODO_ILUMINACION] = ahora
            

def boton3(chip, gpio, nivel, tiempo):
    global buzzer_enable
    ahora = time.time()

    if ahora - ultimo[BTN_SILENCIAR_BUZZER] >= DEBOUNCE:
        if buzzer_enable:
            buzzer_enable = False 

        ultimo[BTN_SILENCIAR_BUZZER] = ahora    
            
def boton4(chip, gpio, nivel, tiempo):
    global modo_emergencia
    ahora = time.time()

    if ahora - ultimo[BTN_REESTABLECER_ALERTA] >= DEBOUNCE:
        # Requerimiento: no volver a NORMAL si el gas sigue alto
        if gas_alto:
            print("[BOTON4] No se puede restablecer: gas/humo sigue alto")
        else:
            modo_emergencia = False
            print("[BOTON4] Emergencia restablecida")

        ultimo[BTN_REESTABLECER_ALERTA] = ahora
    

def boton5(chip, gpio, nivel, tiempo):
    global luces_on
    ahora = time.time()

    if ahora - ultimo[BTN_TOOGLE_LUCES_MANUAL] >= DEBOUNCE:
        if luces_on:
            luces_on = False
        else:
            luces_on = True

        ultimo[BTN_TOOGLE_LUCES_MANUAL] = ahora    

lgpio.gpio_claim_alert(h, BTN_PUERTA, lgpio.FALLING_EDGE, lgpio.SET_PULL_UP)
lgpio.gpio_claim_alert(h, BTN_MODO_ILUMINACION, lgpio.FALLING_EDGE, lgpio.SET_PULL_UP)
lgpio.gpio_claim_alert(h, BTN_SILENCIAR_BUZZER, lgpio.FALLING_EDGE, lgpio.SET_PULL_UP)
lgpio.gpio_claim_alert(h, BTN_REESTABLECER_ALERTA, lgpio.FALLING_EDGE, lgpio.SET_PULL_UP)
lgpio.gpio_claim_alert(h, BTN_TOOGLE_LUCES_MANUAL, lgpio.FALLING_EDGE, lgpio.SET_PULL_UP)

#CREANDO CALLBACKS
cb1 = lgpio.callback(h, BTN_PUERTA, lgpio.FALLING_EDGE, boton1)
cb2 = lgpio.callback(h, BTN_MODO_ILUMINACION, lgpio.FALLING_EDGE, boton2)
cb3 = lgpio.callback(h, BTN_SILENCIAR_BUZZER, lgpio.FALLING_EDGE, boton3)
cb4 = lgpio.callback(h, BTN_REESTABLECER_ALERTA, lgpio.FALLING_EDGE, boton4)
cb5 = lgpio.callback(h, BTN_TOOGLE_LUCES_MANUAL, lgpio.FALLING_EDGE, boton5)

mqtt_pub = MqttPublisher()
mqtt_pub.registrar_comando_callback(aplicar_comando)
mqtt_pub.conectar()

try:
    while True:

        #DHT22--------------------------------
        try:
            temperatura = dht.temperature
            humedad = dht.humidity

            if temperatura != None:
                if temperatura > 30.0:
                    temperatura_alta = True
                elif temperatura < 28.0:
                    temperatura_alta = False

                if humedad is not None and humedad > 70.0:
                    humedad_alta = True
                elif humedad is not None and humedad < 60:
                    humedad_alta = False

                if ventilador_manual is None:
                    if temperatura_alta or humedad_alta:
                        lgpio.gpio_write(h, PIN_VENTILADOR, 1)
                        lgpio.gpio_write(h, PIN_INDICADOR_VENTILADOR, 1)
                        ventilador_activo = True
                    else:
                        lgpio.gpio_write(h, PIN_VENTILADOR, 0)
                        lgpio.gpio_write(h, PIN_INDICADOR_VENTILADOR, 0)
                        ventilador_activo = False

        except RuntimeError as e:
            # En Pi 5 el DHT falla mas seguido por timing; no saltar el resto de sensores
            print(f"[DHT22] Lectura fallida, se reusa el valor anterior: {e}")

        #LDR---------------------------------

        if modo_luces == "AUTO":
            if lgpio.gpio_read(h, LDR) == 1:
                luz = 0
                lgpio.gpio_write(h, PIN_LUCES, 1)
            else:
                luz = 1
                lgpio.gpio_write(h, PIN_LUCES, 0)
        elif modo_luces == "MANUAL":
            if luces_on:
                lgpio.gpio_write(h, PIN_LUCES, 1)
            else:
                lgpio.gpio_write(h, PIN_LUCES, 0)
            

        #MQ135---------------------------
        mq_detecta = lgpio.gpio_read(h, MQ135) == 0

        if time.time() < mq135_listo_desde:
            if not mq135_avisado:
                print(f"[MQ135] Calentando {MQ135_CALENTAMIENTO_S}s; se ignora el gas")
                mq135_avisado = True
            gas = 0
            gas_alto = False
            gas_bajo_seguidas = 0
        elif mq_detecta:
            gas_bajo_seguidas += 1
            if gas_bajo_seguidas >= MQ135_CONFIRMAR:
                gas = 1
                gas_alto = True
        else:
            gas_bajo_seguidas = 0
            gas = 0
            gas_alto = False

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

        #CAMBIO DE ESTADO SEGUN LECTURAS DE SENSORES
        if gas_alto:
            modo_emergencia = True

        if modo_emergencia:
            estado_edificio = "EMERGENCIA"

            lgpio.gpio_write(h, PIN_LED_ROJO, 1)
            lgpio.gpio_write(h, PIN_LED_AMARILLO, 0)
            lgpio.gpio_write(h, PIN_LED_VERDE, 0)

        else:
            if temperatura_alta or humedad_alta:
                estado_edificio = "ADVERTENCIA"

                lgpio.gpio_write(h, PIN_LED_ROJO, 0)
                lgpio.gpio_write(h, PIN_LED_AMARILLO, 1)
                lgpio.gpio_write(h, PIN_LED_VERDE, 0)
            
            else:
                estado_edificio = "NORMAL"
                lgpio.gpio_write(h, PIN_LED_ROJO, 0)
                lgpio.gpio_write(h, PIN_LED_AMARILLO, 0)
                lgpio.gpio_write(h, PIN_LED_VERDE, 1)



        if estado_edificio != "EMERGENCIA":

            buzzer_enable = True
            lgpio.gpio_write(h, PIN_BUZZER, 0)

            if distancia < 2.00 or distancia > 20.00:
                if puerta_abierta:
                    if c_puerta == DELAY_PUERTA:
                        c_puerta = 0
                        set_puerta(False)
                    else:
                        c_puerta += 1

            elif distancia > 7.00 and distancia < 115.00:
                set_puerta(True)

        else:

            if buzzer_enable:
                lgpio.gpio_write(h, PIN_BUZZER, 1)
            else:
                lgpio.gpio_write(h, PIN_BUZZER, 0)

            set_puerta(True)



        if temperatura != None:
            lista_temperatura.append(temperatura)
        else:
            lista_temperatura.append(0.0)

        if humedad != None:
            lista_humedad.append(humedad)
        else:
            lista_humedad.append(0.0)
        
        lista_luz.append(luz)
        lista_gas.append(gas)
        lista_distancia.append(distancia)

       
        #IMPRIMIENDO DATOS EN LA PANTALLA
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

                texto2 = modo_luces
            
                mostrar_lcd(f"{texto1}", f"{texto2}")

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
        if c > 20:
            c =  0
            
            RELATIVE_DIR = Path(__file__).resolve().parent

            ruta_datos = RELATIVE_DIR / "data" / "datos.txt"
            ruta_gas = RELATIVE_DIR / "data" / "gas.txt"
            ruta_humedad = RELATIVE_DIR / "data" / "humedad.txt"
            ruta_luz = RELATIVE_DIR / "data" / "luz.txt"
            ruta_distancia = RELATIVE_DIR / "data" / "distancia.txt"
            ruta_temperatura = RELATIVE_DIR / "data" / "temperatura.txt"

            ruta_evento_puerta = RELATIVE_DIR / "data" / "eventos_puerta.txt"

            print("-" * 50)

            #EVENTOS PUERTA----------------------------------
            with open(ruta_evento_puerta, "w",  encoding="utf-8") as f:
                for p in lista_evento_puerta:
                    f.write(str(p[0]) + "," + str(p[1]) + "\n")
                    
                lista_evento_puerta.clear()
                f.write("$")
            print(ruta_evento_puerta, " generado")

            #TEMPERATURA DATA----------------------------------------------
            
            with open(ruta_datos, "w",  encoding="utf-8") as f:
                for t in lista_temperatura:
                    f.write(str(int(t)) + "\n")
                    
                # lista_temperatura.clear()
                f.write("$")
            print(ruta_datos, " generado")

            #TEMPERATURA
            with open(ruta_temperatura, "w",  encoding="utf-8") as f:
                for t in lista_temperatura:
                    f.write(str(t) + "\n")
                    
                lista_temperatura.clear()
                f.write("$")
            print(ruta_temperatura, " generado")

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
            # print("#", end="", flush=True)

        # Publicar telemetria / estado hacia el broker (dashboard + Backend)
        luces_encendidas = (modo_luces == "AUTO" and luz == 0) or (
            modo_luces == "MANUAL" and luces_on
        )
        mqtt_pub.publicar_ciclo(
            temperatura=temperatura,
            humedad=humedad,
            gas=gas,
            distancia=distancia,
            luz=luz,
            puerta_abierta=puerta_abierta,
            luces_on=luces_encendidas,
            ventilador_activo=ventilador_activo,
            alarma_on=(estado_edificio == "EMERGENCIA" and buzzer_enable),
            estado_global=estado_edificio,
            modo_luces=modo_luces,
        )
        
        time.sleep(1)
    
except KeyboardInterrupt:
    print("\nPrograma finalizado por el usuario")

finally:
    try:
        mqtt_pub.desconectar()
    except Exception:
        pass
    dht.exit()
    lcd.clear()
    lcd.close()

    lgpio.gpio_write(h, PIN_VENTILADOR, 0)
    lgpio.gpio_write(h, PIN_LUCES, 0)
    
    mover_puerta(CERRAR)

    lgpio.gpio_write(h, PIN_BUZZER, 0)

    lgpio.gpio_write(h, PIN_LED_ROJO, 0)
    lgpio.gpio_write(h, PIN_LED_AMARILLO, 0)
    lgpio.gpio_write(h, PIN_LED_VERDE, 0)

    lgpio.gpio_write(h, PIN_INDICADOR_PUERTA, 0)
    lgpio.gpio_write(h, PIN_INDICADOR_VENTILADOR, 0)

    cb1.cancel()
    cb2.cancel()
    cb3.cancel()
    cb4.cancel()
    cb5.cancel()

    lgpio.gpiochip_close(h)

