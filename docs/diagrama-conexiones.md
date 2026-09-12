# Diagrama de conexiones físicas

Numeración **BCM** (igual en Pi 3/4/5). En software se usa **lgpio**, no RPi.GPIO.

Fuente operativa: `sensores/conexiones.txt` y `sensores/main.py`.

## Header y gpiochip

```mermaid
flowchart LR
  subgraph Alimentacion
    V33[3.3 V]
    V5[5 V]
    GND[GND]
  end
  subgraph RP1["Raspberry Pi 5 · gpiochip RP1"]
    CHIP["lgpio /dev/gpiochip4 o gpiochip0"]
  end
  V33 --> CHIP
  V5 --> CHIP
  GND --> CHIP
```

Forzar chip: `export GPIOCHIP=4`.

I2C de la LCD: `sudo raspi-config` → Interface Options → I2C.

## Tabla de pines

### Sensores

| Dispositivo | Señal | GPIO BCM | Notas |
|---|---|---|---|
| DHT22 | DATA | 4 | VCC 3.3 V |
| LDR (D0) | digital | 17 | VCC 3.3 V |
| HC-SR04 | TRIG | 23 | VCC 5 V |
| HC-SR04 | ECHO | 24 | **Divisor 5 V → 3.3 V** |
| MQ-135 | D0 | 27 | VCC 5 V, **divisor**, pull-up en software |
| LCD PCF8574 | SDA | 2 | I2C, dirección `0x27`, VCC 5 V |
| LCD PCF8574 | SCL | 3 | I2C |

### Actuadores e indicadores

| Dispositivo | GPIO BCM |
|---|---|
| Luces de zona (entrada, interior, control) | 16 |
| Ventilador DC | 20 |
| Servomotor puerta | 21 |
| Buzzer | 12 |
| LED verde NORMAL | 25 |
| LED amarillo ADVERTENCIA | 8 |
| LED rojo EMERGENCIA | 7 |
| LED puerta abierta | 11 |
| LED ventilador | 18 |

### Botones (a GND, pull-up interno)

| Función | GPIO BCM |
|---|---|
| 1 Abrir puerta | 6 |
| 2 Modo iluminación AUTO/MANUAL | 13 |
| 3 Silenciar buzzer | 19 |
| 4 Restablecer alerta | 26 |
| 5 Toggle luces en MANUAL | 5 |

## Esquema por subsistema

```mermaid
flowchart TB
  subgraph Ambiental
    DHT22["DHT22 GPIO4"]
    VENT["Ventilador GPIO20"]
    LEDV["LED ventilación GPIO18"]
  end
  subgraph Gas
    MQ135["MQ-135 D0 GPIO27"]
    BUZ["Buzzer GPIO12"]
    LEDR["LED rojo GPIO7"]
  end
  subgraph Acceso
    US["HC-SR04 TRIG23 ECHO24"]
    SRV["Servo GPIO21"]
    LEDP["LED puerta GPIO11"]
  end
  subgraph Luz
    LDR["LDR D0 GPIO17"]
    LEDS["LEDs zonas GPIO16"]
  end
  subgraph Panel
    LCD["LCD I2C 0x27"]
    BTNS["Botones 6 13 19 26 5"]
    EST["LEDs estado 25 8 7"]
  end
  PI[Raspberry Pi 5]
  DHT22 --- PI
  VENT --- PI
  LEDV --- PI
  MQ135 --- PI
  BUZ --- PI
  LEDR --- PI
  US --- PI
  SRV --- PI
  LEDP --- PI
  LDR --- PI
  LEDS --- PI
  LCD --- PI
  BTNS --- PI
  EST --- PI
```

## Niveles de voltaje

Los GPIO de la Pi son **3.3 V**. ECHO del HC-SR04 y D0 del MQ-135 salen a 5 V en muchos módulos: hace falta divisor resistivo. Un 5 V directo en el pin puede dañar el RP1.

El MQ-135 se calibra con el potenciómetro del módulo hasta que, en aire limpio, el LED D0 esté apagado y `python3 sensores/test/mq135.py` muestre `GPIO27=1`.
