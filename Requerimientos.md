# Edificio Inteligente IoT con Raspberry Pi ARM64

En edificios y espacios automatizados es necesario monitorear condiciones del entorno, responder ante eventos y controlar dispositivos. Para esto se propone el siguiente solución.

Se construirá una maqueta física de un edificio la cual tendrá sensores y accionadores los cuales serán controlados y gestionados con una Raspberry Pi ARM64 los datos serán almacenados en MongoDB y mostrados a través de un dashboard web.

# Alcance para esta solución. 
## Maqueta
* Maqueta física de un edificio
* Al menos 3 áreas visibles
* Al menos una puerta debe girar libremente
* Debe tener un perímetro de al menos 5 cm para haer pruebas de proximidad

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
