# Edificio Inteligente IoT con Raspberry Pi ARM64

En edificios y espacios automatizados es necesario monitorear condiciones del entorno, responder ante eventos y controlar dispositivos. Para esto se propone el siguiente solución.

Se construirá una maqueta física de un edificio la cual tendrá sensores y accionadores los cuales serán controlados y gestionados con una Raspberry Pi ARM64 los datos serán almacenados en MongoDB y mostrados a través de un dashboard web.

# Alcance para esta solución. 
## Maqueta
* Maqueta física de un edificio
* Al menos 3 áreas visibles
* Al menos una puerta debe girar libremente
* Debe tener un perímetro de al menos 5 cm para hacer pruebas de proximidad

## Lógica principal
Toda la gestión de esta propuesta se realizará en Python. ya que este módulo es el más grande se dividirá en submódulos para que esté de manera más detallada.

### Gestión de sensores y actuadores
Python leerá los pines GPIO y tomará las lecturas del DHT22, HC-SR04, MQ-2 y el LDR. Analizará los valores comparandolos con los valores umbrales establecidos para activar los actuadores (LEDs, servomotor, buzzer) esto sujeto al estado global (NORMAL, ADVERTENCIA, EMERGENCIA)

### MQT (broker EMQX)
Python utilizará una librería para cominicarse con el broker y tendrá dos roles: 
* **Publicador:** Cada vez que lea un sensor o cambie el estado global del edificio, publicará ese dato en los "topics" correspondientes (ej. edificio/sensores/temperatura).

* **Suscriptor:** Estará escuchando constantemente el topic edificio/control/remoto. Si desde el dashboard se envía el comando de "Abrir Puerta", Python recibe el mensaje e inmediatamente mueve el servomotor.

### Base de datos (MongoDB Atlas)
Python utilizará una librería para comunicarse con MongoDB Atlas en la nube y enviará un documento JSON con la fecha, hora, tipo de sensor y valor cada vez que registre una lectura válida. Guardará los eventos de cambio de estado (ej. "El edificio entró en EMERGENCIA a las 14:00").

### Ensamblador (ARM64)

Python será el puente con lo programado en Ensamblador, Python creará un archivo datos.txt y escribirá las lecturas enteras de temperatura separadas por saltos de línea, añadiendo un caracter $ al final, se ejecutará el archivo binario compilado en ARM64 el cual generará el archivo resultado.txt leerá los valores de MÁX, MIN, AVG y COUNT, y publicará estos resultados hacia MongoDB y el Dashboard mediante MQTT.


# Detalle de cada Subsistema 
A continuación se detallará que componentes utilizará y como funciona cada subsistema de esta solución.

## Sistema de monitoreo ambiental
### **Materiales**
* Sensor DHT11
* Motoreductor DC
* LED inidicador de ventilación

### **Funcionalidad**
* Leer temperatura y humedad de forma períodica
* Publicar ambas lecturas mediante MQTT
* Almacenar cada lectura en MongoDB Atlas con fecha y hora.
* Mostrar las lecturas actuales en el dashboard 
* Graficar el historial de temperaturas y humedad en el dashboard
* Definir al menos dos umbrales (criterio propio)
    * Temperatura alta.
    * Humedad fuera de rango. 
Cuando la temperatura supere el umbral definido, el sistema de monitoreo ambiental tiene que:
    * Activar el Motoreductor DC (ventilador) 
    * Activar LED indicador de ventilación 
    * Cambiar el estado del edificio a ADVERTENCIA
    * Registrar el evento en MongoDB
Cuando la temperatura regrese a la normalidad 
    * Desactivar el motoreductor
    * Desactivar el LED
    * Actualizar el estado del edificio a NORMAL

##Sistema de deteccion de gas o humo


```mermaid
sequenceDiagram
    autonumber
    actor Sensor as Sensor Temp (DHT11)
    participant Py as Backend Python (RPi)
    participant FS as Sistema de Archivos
    participant ASM as Módulo ARM64 (AArch64)
    participant DB as MongoDB Atlas
    participant Broker as MQTT (EMQX)

    loop Cada ciclo de lectura
        Sensor->>Py: Captura temperatura entera
    end

    Note over Py: Acumula >= 20 lecturas reales
    Py->>FS: Escribe "datos.txt" (valores y fin '$')
    Py->>ASM: Ejecuta subprocess("./binario_arm64")
    activate ASM
    
    ASM->>FS: Lee "datos.txt"
    Note over ASM: Procesa enteros y calcula:<br/>MAX, MIN, AVG, COUNT
    ASM->>FS: Escribe "resultado.txt"
    deactivate ASM

    Py->>FS: Lee "resultado.txt"
    Py->>DB: Guarda en colección 'arm64_results'
    Py->>Broker: Publica en 'edificio/arm64/resultados'
```


Asignación de Roles por Especialidad

| Integrante | Rol Principal | Módulos y Responsabilidades Clave |
| :--- | :--- | :--- |
| **`@mynorcifuentes`** *(Coordinador)* | **Módulo ARM64 & Pipeline Técnico** | • Programación en Ensamblador AArch64 (`stats.s`, `Makefile`, depuración con GDB)[cite: 1].<br>• Integración del flujo completo: Python $\rightarrow$ `datos.txt` $\rightarrow$ ARM64 $\rightarrow$ `resultado.txt`[cite: 1].<br>• Revisión de Pull Requests, administración del tablero Kanban en GitHub Projects y supervisión del cronograma. |
| **`@LauraAguilar99`** | **Frontend & Dashboard Web** | • Diseño y desarrollo del Dashboard Web interactivo (HTML/CSS/JS o framework visual)[cite: 1].<br>• Visualización de telemetría actual y gráficas históricas (Temperatura, Humedad, Gas, Distancia, Luz y ARM64)[cite: 1].<br>• Botonera de control remoto (Puerta, Luces AUTO/MANUAL, Ventilador, Silenciar alarma, Restablecer emergencia)[cite: 1]. |
| **`@JosueTerre93`** | **Hardware, Electrónica & Maqueta** | • Construcción arquitectónica de la maqueta física (Entrada Principal, Área Interior y Zona de Emergencia)[cite: 1].<br>• Cableado e integración electrónica de sensores (DHT11/22, MQ-2, HC-SR04, LDR) y actuadores (Servomotor, Buzzer, Ventilador, LEDs)[cite: 1].<br>• Montaje del panel de control local (Pantalla LCD 16x2/20x4 y los 4 botones físicos) y lectura GPIO en Python[cite: 1]. |
| **`@JosueOCordova`** | **Backend Python, MQTT & Cloud DB** | • Configuración y administración del clúster en MongoDB Atlas con las 5 colecciones obligatorias[cite: 1].<br>• Conexión al broker MQTT (EMQX) y gestión de suscripción/publicación en los 12 topics obligatorios[cite: 1].<br>• Lógica central en Python (`state_machine.py`): reglas de los estados `NORMAL`, `ADVERTENCIA` y `EMERGENCIA` |
