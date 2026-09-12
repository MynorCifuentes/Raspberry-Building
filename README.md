# Edificio Inteligente IoT con Raspberry Pi ARM64

Universidad de San Carlos de Guatemala  
Facultad de Ingeniería · Ingeniería en Ciencias y Sistemas  
**Arquitectura de Computadores y Ensambladores 1** · Proyecto 1 · Segundo semestre 2026

Sistema IoT de monitoreo y control para una maqueta física de edificio inteligente. Una Raspberry Pi 5 (Linux aarch64) lee sensores, mueve actuadores, publica telemetría por MQTT (EMQX), persiste datos en MongoDB Atlas, muestra un dashboard web y delega el cálculo estadístico de temperaturas a un binario escrito en ensamblador AArch64.

## Documentación de entrega

Toda la documentación técnica está en Markdown, lista para revisión:

| Documento | Contenido |
|---|---|
| [docs/README.md](docs/README.md) | Índice de la entrega |
| [docs/informe-tecnico.md](docs/informe-tecnico.md) | Informe técnico completo |
| [docs/diagrama-arquitectura.md](docs/diagrama-arquitectura.md) | Arquitectura del sistema |
| [docs/diagrama-conexiones.md](docs/diagrama-conexiones.md) | Conexiones físicas GPIO |
| [docs/diagrama-flujo-arm64.md](docs/diagrama-flujo-arm64.md) | Flujo Python–ARM64 |
| [docs/evidencias-arm64.md](docs/evidencias-arm64.md) | Prueba independiente, `make`, GDB |
| [docs/manual-de-uso.md](docs/manual-de-uso.md) | Arranque, demo y control |

El enunciado original del equipo está en [Requerimientos.md](Requerimientos.md).

## Estructura del repositorio

```
Raspberry-Building/
├── main.py                 Lanzador de Backend, Frontend y sensores
├── requirements.txt        Dependencias Python (Pi 5)
├── Backend/                MQTT, MongoDB Atlas, máquina de estados, puente ARM64
├── Frontend/               Dashboard Flask + MQTT WebSocket
├── sensores/               GPIO, LCD, botones, telemetría física
├── arm64/                  Ensamblador AArch64, Makefile y prueba aislada
└── docs/                   Documentación de entrega
```

## Requisitos

- Raspberry Pi con Linux de 64 bits (desarrollado y probado en Raspberry Pi 5).
- Python 3.11 o superior.
- Broker MQTT **EMQX** (`broker.emqx.io`, puerto 1883 / WebSocket 8083).
- Cluster **MongoDB Atlas** y un archivo `Backend/.env` (no se versiona).
- Paquetes de sistema para GPIO e I2C (solo en la Pi):

```bash
sudo apt update
sudo apt install -y python3-lgpio python3-libgpiod libgpiod2 i2c-tools binutils gdb
sudo raspi-config   # Interface Options -> I2C -> Enable
```

`RPi.GPIO` no se usa: no es compatible con Raspberry Pi 5.

## Configuración

Copiar [Backend/env.example](Backend/env.example) a `Backend/.env` y completar valores reales:

```bash
cp Backend/env.example Backend/.env
```

Variables mínimas:

| Variable | Uso |
|---|---|
| `MONGO_URI` | Cadena de conexión de MongoDB Atlas |
| `MONGO_DB_NAME` | Base de datos (`edificio_iot`) |
| `USE_MOCK_DATA` | `false` en la demo para leer Mongo; `true` solo para UI de prueba |
| `MQTT_HOST` | `broker.emqx.io` |
| `SENSOR_SOURCE` | `auto` (archivos de `sensores/data`, si faltan usa simulación) |

## Instalación

```bash
cd ~/Documents/Raspberry-Building
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install -r requirements.txt
```

`--system-site-packages` permite usar `python3-lgpio` instalado con apt dentro del venv.

## Compilar el módulo ARM64 (solo en la Pi)

```bash
cd arm64
make
make test    # prueba independiente con tests/datos.txt
```

El binario `arm64/arm64_stats` no se sube al repositorio. Hay que compilarlo en la Raspberry.

Depuración con GDB: ver [docs/evidencias-arm64.md](docs/evidencias-arm64.md).

## Ejecución

Con el venv activo, desde la raíz del repo:

```bash
# Demo completa en la maqueta
python3 main.py --with-sensores

# Sin GPIO (Backend + dashboard; sensores desde archivos o simulación)
python3 main.py

# Un solo módulo
python3 main.py --only backend
python3 main.py --only frontend
python3 main.py --only sensores
```

Dashboard: `http://<IP-de-la-Pi>:5000/`

El hardware (`sensores/main.py`) publica lecturas y estado. El Backend guarda en Mongo, ejecuta ARM64 cada 20 temperaturas enteras y atiende `edificio/control/remoto`. El dashboard se suscribe por WebSocket MQTT y envía comandos en texto plano.

## Topics MQTT (obligatorios)

- `edificio/sensores/temperatura`
- `edificio/sensores/humedad`
- `edificio/sensores/gas`
- `edificio/sensores/distancia`
- `edificio/sensores/luz`
- `edificio/actuadores/puerta`
- `edificio/actuadores/luces`
- `edificio/actuadores/ventilador`
- `edificio/actuadores/alarma`
- `edificio/estado/global`
- `edificio/control/remoto`
- `edificio/arm64/resultados`

Detalle: [docs/informe-tecnico.md](docs/informe-tecnico.md).

## Colecciones MongoDB Atlas

`sensor_readings`, `events`, `commands`, `arm64_results`, `system_status`.

## Subsistemas

1. Monitoreo ambiental (DHT22, ventilador, LED de ventilación).
2. Detección de gas o humo (MQ-135, buzzer, LED rojo).
3. Acceso (HC-SR04, servo, LED de puerta).
4. Iluminación (LDR, LEDs de zona, AUTO/MANUAL).
5. Estado global NORMAL / ADVERTENCIA / EMERGENCIA.
6. Panel físico (LCD 16x2 y botones).

## Licencia y uso académico

Proyecto de curso. El código y la documentación se entregan para la evaluación del Proyecto 1.
