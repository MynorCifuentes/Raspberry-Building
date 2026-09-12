# Manual de uso y demostración

Cómo arrancar el sistema en la Raspberry Pi 5 y qué mostrar en la calificación.

## 1. Una sola vez

```bash
sudo apt update
sudo apt install -y python3-lgpio python3-libgpiod libgpiod2 i2c-tools binutils gdb
sudo raspi-config
# Interface Options -> I2C -> Enable, luego reiniciar si lo pide

cd ~/Documents/Raspberry-Building
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install -r requirements.txt
cp Backend/env.example Backend/.env
# editar Backend/.env: MONGO_URI, USE_MOCK_DATA=false
```

Calibrar MQ-135: en aire limpio el LED D0 del módulo apagado y `python3 sensores/test/mq135.py` con `GPIO27=1`.

```bash
cd arm64
make
make test
```

## 2. Arranque de la demo

```bash
source venv/bin/activate
cd ~/Documents/Raspberry-Building
python3 main.py --with-sensores
```

Dashboard: `http://<IP-de-la-Pi>:5000/`

Tres procesos: Backend, Flask y GPIO. Ctrl+C detiene los tres.

## 3. Guion de calificación

### Maqueta

Mostrar entrada, interior y sala de control. LCD rotando temperatura, gas, distancia, luces, puerta y estado.

### Ambiental

Aproximar calor al DHT22: ventilador y LED de ventilación, LED amarillo, estado ADVERTENCIA. Al enfriar, vuelta a NORMAL si no hay gas.

### Gas / emergencia

Tras 60 s de arranque, acercar alcohol al MQ-135 (sin llama): LED rojo, buzzer, puerta abierta, LCD NIVEL ALTO, dashboard EMERGENCIA. Alejar, esperar ACEPTABLE, botón 4: vuelve a NORMAL. Con gas aún alto el botón 4 no restablece.

### Acceso

Objeto frente al HC-SR04: puerta y LED de puerta. Dashboard Abrir/Cerrar. Botón 1 abre.

### Luces

Tapar el LDR en AUTO: luces ON. Botón 2 pasa a MANUAL; botón 5 enciende/apaga.

### MQTT

Ticker del dashboard con topics `edificio/sensores/...` y `edificio/actuadores/...`. Comando remoto visible en actuadores.

### MongoDB

Atlas: `sensor_readings`, `events`, `commands`, `arm64_results`, `system_status`.

### ARM64

`cd arm64 && make test` y, con el sistema corriendo, `COUNT=20` en dashboard y `arm64/resultado.txt`. GDB: [evidencias-arm64.md](evidencias-arm64.md).

## 4. Módulos por separado

```bash
python3 main.py --only sensores
python3 main.py --only backend
python3 main.py --only frontend
```

Pruebas de hardware:

```bash
cd sensores
python3 test/dht22.py
python3 test/mq135.py
python3 test/ldr.py
python3 test/hcsr04.py
python3 test/lcd.py
```

## 5. Fallos frecuentes

| Síntoma | Qué revisar |
|---|---|
| Emergencia al encender | Calentamiento 60 s; potenciómetro MQ-135; `GPIO27=1` en aire limpio |
| LCD no abre | I2C habilitado; dirección `0x27` (`i2cdetect -y 1`) |
| GPIO no responde | `lgpio` de apt; `GPIOCHIP=4` en Pi 5 |
| Dashboard sin Mongo | `USE_MOCK_DATA=false` y `MONGO_URI` |
| Dashboard en 450 ppm de gas | Backend antiguo que mapeaba 0/1 a ppm; usar el código actual |
| ARM64 FileNotFoundError | `cd arm64 && make` |
| DHT `None` | Normal en Pi 5; el programa reutiliza la última lectura válida |

## 6. Documentos a tener abiertos

- [informe-tecnico.md](informe-tecnico.md)
- [diagrama-arquitectura.md](diagrama-arquitectura.md)
- [diagrama-conexiones.md](diagrama-conexiones.md)
- [diagrama-flujo-arm64.md](diagrama-flujo-arm64.md)
- [evidencias-arm64.md](evidencias-arm64.md)
