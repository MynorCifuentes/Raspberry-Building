# Informe técnico

**Proyecto:** Edificio Inteligente IoT con Raspberry Pi ARM64  
**Curso:** Arquitectura de Computadores y Ensambladores 1  
**Institución:** Universidad de San Carlos de Guatemala, Facultad de Ingeniería  
**Período:** Segundo semestre 2026  
**Plataforma:** Raspberry Pi 5, Linux aarch64, Python 3, ensamblador AArch64  

---

## 1. Introducción

El sistema automatiza una maqueta física de edificio inteligente. Debe medir el entorno, reaccionar con actuadores, permitir control local y remoto, guardar historial y procesar lecturas reales de temperatura en ensamblador ARM64.

La lógica de alto nivel está en Python. El cálculo de máximo, mínimo, promedio entero y conteo **no** se hace en Python: Python solo genera `datos.txt`, ejecuta el binario `arm64_stats`, lee `resultado.txt` y publica el resultado.

Este informe describe la arquitectura real del repositorio, no un diseño genérico.

## 2. Objetivos

- Integrar sensores, actuadores, MQTT (EMQX), MongoDB Atlas y un dashboard web sobre Raspberry Pi ARM64.
- Mantener un estado global NORMAL, ADVERTENCIA o EMERGENCIA según umbrales.
- Procesar al menos 20 temperaturas enteras reales con un programa AArch64 independiente e integrado.

## 3. Arquitectura general

El sistema se parte en tres procesos Python y un binario nativo:

| Módulo | Ruta | Responsabilidad |
|---|---|---|
| Hardware | `sensores/main.py` | GPIO, LCD, botones, reglas locales, publicación MQTT de sensores y estado |
| Backend | `Backend/main.py` | Persistencia MongoDB, comandos remotos, máquina de estados, puente ARM64 |
| Dashboard | `Frontend/app.py` | UI Flask, REST de historial, MQTT WebSocket para datos en vivo y comandos |
| ARM64 | `arm64/src/stats.s` | MAX, MIN, AVG truncado, COUNT sobre `datos.txt` |

El lanzador `main.py` en la raíz arranca esos procesos. No mezcla lógica: solo crea subprocesos.

Cuando el hardware está en marcha, **él** es la fuente de verdad de GPIO y de los topics `edificio/sensores/*`, `edificio/actuadores/*` y `edificio/estado/global`. El Backend no republica esas lecturas ni esos actuadores para no pisar el valor vivo. Sí guarda en Mongo, atiende `edificio/control/remoto` y, al recibir un comando, lo reenvía a `edificio/control/actuadores` para que el GPIO lo ejecute.

Diagrama: [diagrama-arquitectura.md](diagrama-arquitectura.md).

## 4. Maqueta y hardware

La maqueta representa al menos tres zonas visibles: entrada principal (ultrasonido, servo, LED de puerta), interior (DHT22, LDR, luces, ventilador) y sala de control o emergencia (LCD, botones, LEDs de estado, buzzer, MQ-135).

Los pines BCM y el aviso de divisor de voltaje en ECHO y DO del MQ-135 están en [diagrama-conexiones.md](diagrama-conexiones.md) y en `sensores/conexiones.txt`.

En Raspberry Pi 5 no se usa `RPi.GPIO`. El acceso al header es `lgpio` sobre el gpiochip del RP1 (`gpiochip4` o `gpiochip0` según el kernel). `sensores/gpio_pi.py` detecta el chip; se puede forzar con `GPIOCHIP`.

## 5. Subsistemas

### 5.1 Monitoreo ambiental

- Sensor: DHT22 en GPIO4 (`use_pulseio=False`, bitbang; PulseIn no es fiable en Pi 5).
- Actuadores: ventilador en GPIO20 y LED indicador en GPIO18.
- Umbrales en el hardware: temperatura alta por encima de 30 °C (baja de ADVERTENCIA bajo 28 °C); humedad alta por encima de 70 % (recupera bajo 60 %).
- Efecto: ventilador e indicador ON, estado global ADVERTENCIA si no hay emergencia.
- Si el DHT22 no entrega número (frecuente en Pi 5), se conserva la última lectura válida; no se publica `None`.
- MQTT: `edificio/sensores/temperatura`, `edificio/sensores/humedad`.
- MongoDB: cada ciclo del Backend inserta el documento en `sensor_readings`. Un cambio de estado queda en `events`.

### 5.2 Detección de gas o humo

- Sensor: MQ-135, salida digital D0 en GPIO27 (pull-up). Convención: **LOW = gas alto (1)**, **HIGH = aceptable (0)**.
- El módulo calienta en LOW. Durante 60 s al arranque se ignora el gas. Después se exigen 5 lecturas LOW seguidas antes de marcar emergencia.
- Actuadores: buzzer GPIO12, LED rojo GPIO7, apertura de puerta.
- Latch: `modo_emergencia` permanece hasta `RESTABLECER` / botón 4, y **solo si el gas ya no está alto**.
- El Backend trata `0`/`1` como digital. No convierte `1` en 450 ppm. La simulación sí usa umbrales 300 / 400 ppm.

### 5.3 Acceso automatizado

- HC-SR04: TRIG GPIO23, ECHO GPIO24 (divisor 5 V → 3.3 V).
- Servo en GPIO21; LED de puerta GPIO11.
- Si hay objeto en el rango de aproximación, se abre la puerta; tras un retardo se cierra si ya no hay presencia. En EMERGENCIA la puerta se abre y no se cierra.
- Control remoto: `ABRIR_PUERTA` / `CERRAR_PUERTA`.
- Control local: botón 1 (GPIO6) abre la puerta. Cierre por ultrasonido, dashboard o fin de emergencia.
- MQTT: `edificio/sensores/distancia`, `edificio/actuadores/puerta` (`ABIERTA` / `CERRADA`).

### 5.4 Iluminación inteligente

- LDR digital D0 en GPIO17. En modo AUTO: GPIO 1 = oscuridad → luces ON (`luz = 0`); GPIO 0 = claridad → luces OFF (`luz = 1`).
- Luces de zona: GPIO16. En la maqueta se distribuyen LEDs de entrada, interior y control sobre esa línea.
- Modo AUTO/MANUAL: botón 2 (GPIO13) y comandos `MODO_AUTO` / `MODO_MANUAL` (aliases `LUCES_AUTO` / `LUCES_MANUAL`). Encendido manual: `ENCENDER_LUCES` / `APAGAR_LUCES` y botón 5 (GPIO5).
- Publicación: `edificio/actuadores/luces` con formato `ENCENDIDO|AUTO` o `APAGADO|MANUAL`.

### 5.5 Estado global y alarmas

| Estado | Condición | LED |
|---|---|---|
| NORMAL | Sensores en rango seguro | Verde GPIO25 |
| ADVERTENCIA | Temperatura o humedad fuera de rango, sin gas crítico | Amarillo GPIO8 |
| EMERGENCIA | Gas/humo alto (latch) | Rojo GPIO7 + buzzer |

El estado se publica en `edificio/estado/global` y se guarda en `system_status` (un documento actual, no un historial interminable).

### 5.6 Panel de control físico

LCD 16x2 I2C (PCF8574, dirección `0x27`), rotación:

1. Temperatura y humedad  
2. Nivel de gas (ACEPTABLE / NIVEL ALTO)  
3. Distancia  
4. Luces y modo  
5. Puerta  
6. Estado del edificio  

Botones (todos con pull-up, flanco de bajada):

| Botón | GPIO | Función |
|---|---|---|
| 1 | 6 | Abrir puerta |
| 2 | 13 | Alternar AUTO / MANUAL de luces |
| 3 | 19 | Silenciar buzzer |
| 4 | 26 | Restablecer alerta (si el gas ya es seguro) y publicar `RESTABLECER` |
| 5 | 5 | Encender/apagar luces en modo manual |

El botón 4 llama a la misma rutina de comando que MQTT y publica en `edificio/control/remoto`, para que Backend, Mongo y dashboard bajen el estado global juntos.

## 6. Comunicación MQTT

Broker: **EMQX** público `broker.emqx.io`.

- TCP 1883: `sensores/mqtt_publisher.py` y `Backend/mqtt_handler.py` (`paho-mqtt`, Callback API v2).
- WebSocket 8083: dashboard (`mqtt.js` en el navegador).

No se sustituye MQTT por lecturas directas entre dashboard y GPIO. El REST de Flask es respaldo de historial y arranque; los valores en vivo van por topics.

### 6.1 Topics

| Topic | Dirección | Payload |
|---|---|---|
| `edificio/sensores/temperatura` | Hardware → broker | Número (°C) |
| `edificio/sensores/humedad` | Hardware → broker | Número (%) |
| `edificio/sensores/gas` | Hardware → broker | `0` aceptable, `1` alto |
| `edificio/sensores/distancia` | Hardware → broker | cm |
| `edificio/sensores/luz` | Hardware → broker | `0` oscuro / luces ON, `1` claro |
| `edificio/actuadores/puerta` | Hardware → broker | `ABIERTA` / `CERRADA` |
| `edificio/actuadores/luces` | Hardware → broker | `ENCENDIDO\|AUTO` o `APAGADO\|MANUAL` |
| `edificio/actuadores/ventilador` | Hardware → broker | `ON` / `OFF` |
| `edificio/actuadores/alarma` | Hardware → broker | `ON` / `OFF` |
| `edificio/estado/global` | Hardware → broker | `NORMAL` / `ADVERTENCIA` / `EMERGENCIA` |
| `edificio/control/remoto` | Dashboard → broker | Comando en texto plano |
| `edificio/control/actuadores` | Backend → hardware | Mismo comando canónico |
| `edificio/arm64/resultados` | Backend → broker | `MÁX=..\nMIN=..\nAVG=..\nCOUNT=..` |

### 6.2 Comandos

El dashboard publica el `data-accion` del botón, sin JSON. El Backend traduce aliases:

| Dashboard | Canónico |
|---|---|
| `LUCES_ON` | `ENCENDER_LUCES` |
| `LUCES_OFF` | `APAGAR_LUCES` |
| `LUCES_AUTO` | `MODO_AUTO` |
| `LUCES_MANUAL` | `MODO_MANUAL` |
| `VENTILADOR_ON` | `ACTIVAR_VENTILADOR` |
| `VENTILADOR_OFF` | `DESACTIVAR_VENTILADOR` |
| `RESET_EMERGENCIA` | `RESTABLECER` |
| `ABRIR_PUERTA`, `CERRAR_PUERTA`, `SILENCIAR_ALARMA` | iguales |

`RESTABLECER` se rechaza si el gas sigue alto (hardware y Backend).

## 7. Persistencia MongoDB Atlas

Base de datos: `edificio_iot`. Conexión: `MONGO_URI` en `Backend/.env`.

### 7.1 `sensor_readings`

```json
{
  "temperatura": 29.5,
  "humedad": 46.4,
  "gas": 0,
  "distancia": 18.2,
  "luz": 1,
  "timestamp": "2026-09-11 21:15:03"
}
```

### 7.2 `events`

Cambio de estado global:

```json
{
  "tipo": "CAMBIO_ESTADO",
  "descripcion": "Estado cambio de NORMAL a EMERGENCIA",
  "estado_anterior": "NORMAL",
  "estado_nuevo": "EMERGENCIA",
  "temperatura": 29.5,
  "gas": 1,
  "timestamp": "2026-09-11 21:16:10"
}
```

El dashboard acepta `estado_global` o `estado_nuevo`.

### 7.3 `commands`

```json
{
  "comando": "ABRIR_PUERTA",
  "origen": "dashboard",
  "timestamp": "2026-09-11 21:17:01"
}
```

### 7.4 `arm64_results`

```json
{
  "maximo": 27,
  "minimo": 21,
  "promedio": 24,
  "cantidad": 20,
  "timestamp": "2026-09-11 21:20:00"
}
```

### 7.5 `system_status`

Un solo documento (se reemplaza en cada ciclo):

```json
{
  "estado_global": "NORMAL",
  "puerta": "CERRADA",
  "luces": "APAGADO",
  "modo_iluminacion": "AUTOMATICO",
  "ventilador": "OFF",
  "alarma": "OFF",
  "timestamp": "2026-09-11 21:20:05"
}
```

## 8. Dashboard web

Flask sirve `Frontend/templates/index.html`. El navegador:

1. Pinta telemetría, beacon de estado, actuadores, ARM64, gráficas e historial.
2. Se conecta a `ws://broker.emqx.io:8083/mqtt` y se suscribe a los topics del enunciado.
3. Envía comandos a `edificio/control/remoto`.
4. Usa REST (`/api/readings/history`, `/api/events`, `/api/commands`, `/api/arm64/history`) para gráficas e historial.

Con `USE_MOCK_DATA=false` el REST lee Atlas. `/api/status` usa `system_status` y, si hace falta, `events`.

## 9. Módulo ARM64

Ver también [diagrama-flujo-arm64.md](diagrama-flujo-arm64.md) y [evidencias-arm64.md](evidencias-arm64.md).

### 9.1 Contrato de archivos

`datos.txt` (enteros, un valor por línea, `$` al final):

```
23
25
21
27
$
```

`resultado.txt` (promedio **truncado**):

```
MÁX=27
MIN=21
AVG=24
COUNT=4
```

En la prueba de 4 números el promedio es 96/4 = 24. En producción el Backend acumula **20** temperaturas reales (`INTERVALO_ARM64`).

### 9.2 Qué hace Python y qué no

`Backend/arm64_handler.py`:

1. Redondea cada temperatura a entero y la acumula.
2. Escribe `arm64/datos.txt` con `$`.
3. Ejecuta `./arm64_stats` (cwd `arm64/`).
4. Parsea `arm64/resultado.txt`.
5. Inserta en `arm64_results` y publica `edificio/arm64/resultados`.

No calcula MAX/MIN/AVG/COUNT. Eso está en `arm64/src/stats.s` con syscalls Linux (`openat`, `read`, `write`, `close`, `exit`) y `udiv` para el promedio.

### 9.3 Ensamblador

- Recorre el buffer byte a byte.
- Digito ASCII → valor (`sub #48`).
- Número = `acumulado * 10 + dígito`.
- `\n` cierra un número; `$` termina (también acepta `27$` sin salto previo).
- MAX, MIN, SUM, COUNT en registros; AVG = SUM / COUNT (entero).
- Escribe las cuatro líneas con las etiquetas exigidas, incluida `MÁX=` con tilde.

Compilación: `as -g` y `ld` (`arm64/Makefile`).

## 10. Decisiones de diseño

1. **Tres procesos en lugar de un monolito.** El GPIO no debe bloquearse si Mongo o el dashboard fallan.
2. **Hardware como publicador de sensores.** Evita que el Backend, con archivos de ~20 s, pise gas/luz en el dashboard.
3. **Gas digital, no ppm inventados.** El MQ-135 de la maqueta es D0. Mapear `1` → 450 disparaba emergencia permanente en el Backend.
4. **Calentamiento del MQ-135.** 60 s + 5 confirmaciones evitan emergencia al encender.
5. **Latch de emergencia.** Cumple la restricción de no volver a NORMAL con gas alto.
6. **lgpio en Pi 5.** `RPi.GPIO` no controla el RP1.
7. **Enteros hacia ARM64.** El enunciado prohíbe flotantes en el binario.
8. **Broker EMQX público.** No hay que instalar Mosquitto en la Pi para la demo; los topics son los del enunciado.

## 11. Pruebas

| Prueba | Cómo |
|---|---|
| DHT22, LDR, MQ-135, HC-SR04, LCD | `sensores/test/*.py` |
| MQTT comando | `Backend/tests/test_mqtt.py` |
| Aliases dashboard | `Backend/tests/test_integracion_frontend.py` |
| ARM64 aislado | `cd arm64 && make test` |
| ARM64 + GDB | [evidencias-arm64.md](evidencias-arm64.md) |
| Sistema completo | `python3 main.py --with-sensores` y dashboard |

## 12. Conclusión

El repositorio cubre los subsistemas obligatorios, los topics MQTT, las cinco colecciones Atlas y el flujo Python–ARM64–Mongo–dashboard. El ensamblador es un binario con syscalls, no un cálculo hecho en Python. La documentación de esta carpeta `docs/` es la entrega escrita del proyecto.
