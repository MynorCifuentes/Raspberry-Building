# Flujo Python – ARM64

Enunciado: Python genera `datos.txt` con temperaturas reales enteras (mínimo 20), el programa AArch64 calcula estadísticas y escribe `resultado.txt`, Python persiste y publica. **Python no calcula MAX, MIN, AVG ni COUNT.**

## Secuencia integrada

```mermaid
sequenceDiagram
  participant DHT as DHT22
  participant HW as sensores/main.py
  participant BE as Backend/arm64_handler.py
  participant DAT as arm64/datos.txt
  participant BIN as arm64_stats AArch64
  participant RES as arm64/resultado.txt
  participant DB as MongoDB arm64_results
  participant MQTT as edificio/arm64/resultados
  participant UI as Dashboard

  loop Cada lectura válida
    DHT->>HW: temperatura °C
    HW->>BE: archivo sensores/data o MQTT / ciclo Backend
    BE->>BE: int(round(t)) acumular
  end

  Note over BE: Cuando hay 20 enteros
  BE->>DAT: una línea por valor y $
  BE->>BIN: subprocess ./arm64_stats
  BIN->>DAT: openat + read
  BIN->>BIN: ASCII a entero, MAX MIN SUM COUNT, AVG = SUM/COUNT
  BIN->>RES: MÁX= MIN= AVG= COUNT=
  BE->>RES: parsear
  BE->>DB: insertar
  BE->>MQTT: publicar texto
  MQTT->>UI: MÁX MIN AVG COUNT
```

## Archivos

| Archivo | Quién lo escribe | Quién lo lee |
|---|---|---|
| `arm64/datos.txt` | `Arm64Handler.escribir_datos()` | `arm64_stats` |
| `arm64/resultado.txt` | `arm64_stats` | `Arm64Handler.parsear_resultado()` |
| `arm64/tests/datos.txt` | versionado (prueba conocida) | `make test` (copia a `arm64/datos.txt`) |

`sensores/data/datos.txt` es una copia entera de temperaturas para inspección; el binario que califica el curso se ejecuta sobre **`arm64/datos.txt`**.

## Formato de entrada (obligatorio)

```
23
25
21
27
$
```

- Un entero por línea (temperaturas ya redondeadas).
- `$` termina el lote.
- Mínimo 20 lecturas reales en la demo integrada.

## Formato de salida (obligatorio)

```
MÁX=27
MIN=21
AVG=24
COUNT=4
```

AVG es división entera (`udiv`): 96 / 4 = 24. No hay redondeo hacia arriba en ensamblador.

## Qué está prohibido en Python

`Backend/arm64_handler.py` no llama a `max()`, `min()` ni promedio sobre las temperaturas para el resultado publicado. Solo:

1. genera `datos.txt`;
2. ejecuta el binario;
3. lee `resultado.txt`;
4. guarda en MongoDB;
5. publica MQTT.

## Prueba independiente vs integración

```mermaid
flowchart LR
  subgraph Aislada
    T[arm64/tests/datos.txt] --> MAKE[make test]
    MAKE --> R1[resultado.txt en pantalla]
  end
  subgraph Integrada
    DHT2[DHT22 real] --> PY[20 enteros]
    PY --> D2[arm64/datos.txt]
    D2 --> BIN2[arm64_stats]
    BIN2 --> R2[resultado.txt]
    R2 --> MONGO[(Atlas)]
    R2 --> DASH[Dashboard]
  end
```

Comandos y GDB: [evidencias-arm64.md](evidencias-arm64.md).
