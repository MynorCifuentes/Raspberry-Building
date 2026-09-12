# Diagrama de arquitectura

Edificio Inteligente IoT · Raspberry Pi ARM64 · EMQX + MongoDB Atlas

## Vista de bloques

```mermaid
flowchart TB
  subgraph Maqueta["Maqueta física"]
    DHT[DHT22]
    MQ[MQ-135]
    US[HC-SR04]
    LDR[LDR]
    LCD[LCD 16x2 I2C]
    BTN[Botones 1 a 5]
    ACT[Servo / luces / ventilador / buzzer / LEDs]
  end

  subgraph Pi["Raspberry Pi 5 Linux aarch64"]
    HW["sensores/main.py\nGPIO + LCD + MQTT"]
    BE["Backend/main.py\nMongo + comandos + ARM64"]
    FE["Frontend/app.py\nFlask dashboard"]
    ASM["arm64_stats\nAArch64"]
    TXT["arm64/datos.txt\narm64/resultado.txt"]
  end

  MQTT["Broker EMQX\nbroker.emqx.io:1883\nWebSocket :8083"]
  ATLAS[("MongoDB Atlas\nedificio_iot")]
  NAV[Navegador]

  DHT --> HW
  MQ --> HW
  US --> HW
  LDR --> HW
  BTN --> HW
  LCD --- HW
  HW --> ACT

  HW -->|"edificio/sensores/*\nedificio/actuadores/*\nedificio/estado/global"| MQTT
  MQTT -->|"edificio/control/remoto\nedificio/control/actuadores"| HW

  MQTT --> BE
  BE -->|"edificio/control/actuadores\nedificio/arm64/resultados"| MQTT
  BE --> ATLAS
  BE --> TXT
  TXT --> ASM
  ASM --> TXT
  BE --> ASM

  FE --> ATLAS
  NAV --> FE
  NAV -->|"MQTT WebSocket"| MQTT
  MQTT --> NAV
```

## Flujo de un comando remoto

```mermaid
sequenceDiagram
  actor Usuario
  participant Dash as Dashboard
  participant Broker as EMQX
  participant Back as Backend
  participant HW as sensores/main.py
  participant DB as MongoDB Atlas

  Usuario->>Dash: Clic ABRIR_PUERTA
  Dash->>Broker: edificio/control/remoto ABRIR_PUERTA
  Broker->>Back: mismo topic
  Back->>DB: commands
  Back->>Broker: edificio/control/actuadores ABRIR_PUERTA
  Broker->>HW: ejecutar servo
  HW->>Broker: edificio/actuadores/puerta ABIERTA
  Broker->>Dash: actualizar pill
```

## Responsabilidad de cada proceso

| Proceso | Publica | Consume | Disco / nube |
|---|---|---|---|
| `sensores/main.py` | Sensores, actuadores, estado global | `edificio/control/remoto` y `edificio/control/actuadores` | `sensores/data/*.txt` |
| `Backend/main.py` | ARM64 y, en simulación, sensores/actuadores | `edificio/control/remoto` | MongoDB Atlas, `arm64/datos.txt` |
| `Frontend/app.py` | Nada de telemetría (el JS publica comandos) | REST de historial | Lee Atlas si `USE_MOCK_DATA=false` |
| Navegador | `edificio/control/remoto` | Todos los topics de telemetría y ARM64 | — |

Con hardware activo el Backend **no** republica `edificio/sensores/*` ni los actuadores: esa telemetría ya la envía GPIO cada segundo.
