# Edificio Inteligente IoT con Raspberry Pi ARM64

En edificios y espacios automatizados es necesario monitorear condiciones del entorno, responder ante eventos y controlar dispositivos. Para esto se propone la siguiente solución.

Se construirá una maqueta física de un edificio la cual tendrá sensores y accionadores los cuales serán controlados y gestionados con una Raspberry Pi ARM64, los datos serán almacenados en MongoDB y mostrados a través de un dashboard web.

# Alcance para esta solución
## Maqueta
* Maqueta física de un edificio inteligente con al menos 3 áreas visibles (entrada principal, área interior y sala de control o zona de emergencia).
* No se aceptarán únicamente sensores y actuadores montados en protoboard sin una estructura física que represente el edificio.
* Al menos una puerta debe girar libremente accionada por un servomotor.
* Debe tener un perímetro de al menos 5 cm para hacer pruebas de proximidad.

## Lógica principal
Toda la gestión de esta propuesta se realizará en Python. Ya que este módulo es el más grande, se dividirá en submódulos para que esté de manera más detallada:

### Gestión de sensores y actuadores
Python leerá los pines GPIO y tomará las lecturas del DHT11/DHT22, HC-SR04, MQ-2/MQ-135 y el LDR. Analizará los valores comparándolos con los valores umbrales establecidos para activar los actuadores (LEDs, servomotor, buzzer, ventilador DC/motorreductor) esto sujeto al estado global (NORMAL, ADVERTENCIA, EMERGENCIA).

### MQTT (broker EMQX)
Python utilizará una librería para comunicarse con el broker EMQX y tendrá dos roles:
* **Publicador:** Cada vez que lea un sensor o cambie el estado global del edificio, publicará ese dato en los "topics" correspondientes (ej. edificio/sensores/temperatura).
* **Suscriptor:** Estará escuchando constantemente los comandos de control remoto en los topics de control. Si desde el dashboard se envía un comando como "Abrir Puerta", Python recibe el mensaje e inmediatamente mueve el servomotor.

### Base de datos (MongoDB Atlas)
Python utilizará una librería para comunicarse con MongoDB Atlas en la nube y enviará documentos estructurados con la fecha, hora, tipo de sensor y valor cada vez que registre una lectura válida. Guardará los eventos de cambio de estado (ej. "El edificio entró en EMERGENCIA a las 14:00") y los comandos remotos o locales.

### Ensamblador (ARM64)
Python será el puente con lo programado en Ensamblador. Python creará un archivo `datos.txt` y escribirá las lecturas enteras de temperatura (obtenidas del sensor real, mínimo 20 lecturas) separadas por saltos de línea, añadiendo un carácter `$` al final. Se ejecutará el archivo binario compilado en ARM64, el cual generará el archivo `resultado.txt` tras calcular los valores de MÁX, MIN, AVG y COUNT. Python leerá estos resultados y los publicará hacia MongoDB y el Dashboard mediante MQTT.

---

# Detalle de cada Subsistema 
A continuación se detallará qué componentes utilizará y cómo funciona cada subsistema de esta solución.

## 1. Sistema de monitoreo ambiental
### **Materiales**
* Sensor DHT11 o DHT22
* Motorreductor DC o Ventilador DC
* LED indicador de ventilación

### **Funcionalidad**
* Leer temperatura y humedad de forma periódica.
* Publicar ambas lecturas mediante MQTT.
* Almacenar cada lectura en MongoDB Atlas con fecha y hora.
* Mostrar las lecturas actuales en el dashboard.
* Graficar el historial de temperaturas y humedad en el dashboard.
* Definir al menos dos umbrales (temperatura alta y humedad fuera de rango):
  * Cuando la temperatura supere el umbral definido:
    * Activar el ventilador DC / motorreductor.
    * Activar el LED indicador de ventilación.
    * Cambiar el estado global del edificio a **ADVERTENCIA**.
    * Registrar el evento de alerta en MongoDB Atlas.
  * Cuando la temperatura regrese a la normalidad:
    * Desactivar el motorreductor/ventilador.
    * Desactivar el LED indicador.
    * Actualizar el estado del edificio al correspondiente (ej. **NORMAL**).

## 2. Sistema de detección de gas o humo
### **Materiales**
* Sensor MQ-2 o MQ-135
* Buzzer (zumbador)
* LED rojo de emergencia

### **Funcionalidad**
* Monitorear continuamente el valor analógico/digital del sensor de gas o humo.
* Publicar las lecturas en tiempo real mediante MQTT.
* Almacenar de forma persistente cada lectura en MongoDB Atlas.
* Mostrar el valor actual y el historial gráfico del nivel de gas o humo en el dashboard.
* Cuando el valor detectado supere el umbral de peligro definido:
  * Activar el buzzer para emitir una alerta sonora.
  * Encender el LED rojo de emergencia para señalización visual.
  * Cambiar de forma inmediata el estado global del edificio a **EMERGENCIA**.
  * Mostrar una alerta visual destacada en el dashboard.
  * Registrar el evento de emergencia en la colección correspondiente de MongoDB Atlas.
  * **Abrir automáticamente la puerta de acceso principal** (vía el servomotor del sistema de acceso) para simular y facilitar una evacuación de emergencia.
* **Restricción de seguridad:** El sistema no podrá volver bajo ninguna circunstancia al estado NORMAL mientras la concentración de gas o humo siga por encima del umbral seguro.

## 3. Sistema de acceso automatizado
### **Materiales**
* Sensor ultrasónico HC-SR04
* Servomotor SG90 (o equivalente) para el mecanismo de la puerta
* LED indicador de puerta abierta

### **Funcionalidad**
* Medir la distancia de un objeto o persona que se aproxime frente a la entrada principal del edificio.
* Publicar la distancia medida mediante MQTT.
* Almacenar todas las mediciones en MongoDB Atlas.
* Mostrar la distancia en tiempo real y el estado de la puerta (**ABIERTA** o **CERRADA**) en el dashboard.
* Graficar el historial de distancia en el dashboard.
* **Control por aproximación (Modo Local Automatizado):** Si el sensor detecta un objeto dentro del rango de proximidad configurado (perímetro de al menos 5 cm):
  * Abrir automáticamente la puerta girando el servomotor.
  * Encender el LED indicador de puerta.
  * Registrar el evento de apertura automática en MongoDB Atlas.
  * Después de un tiempo pre-configurado de espera, la puerta deberá cerrarse automáticamente de forma segura.
* **Control Manual Local y Remoto:** 
  * Permitir abrir y cerrar la puerta de manera remota mediante comandos desde el dashboard.
  * Permitir abrir y cerrar la puerta de forma local mediante un botón físico conectado al panel local.

## 4. Sistema de iluminación inteligente
### **Materiales**
* Sensor LDR (fotorresistencia) o sensor de luz equivalente
* Mínimo tres (3) LEDs distribuidos en distintas zonas de la maqueta (ej. entrada, interior, sala de control)

### **Funcionalidad**
* Medir periódicamente el nivel de iluminación ambiental.
* Publicar las lecturas de luminosidad mediante MQTT.
* Almacenar los datos de iluminación en MongoDB Atlas.
* Mostrar y graficar el nivel de luz en el dashboard.
* **Modo AUTOMÁTICO:**
  * Encender automáticamente los LEDs distribuidos en las zonas de la maqueta cuando la luz ambiental esté por debajo de un umbral oscuro definido.
  * Apagar automáticamente las luces cuando la iluminación natural externa sea suficiente.
* **Modo MANUAL:**
  * Permitir encender y apagar de forma remota las luces individuales o por zonas desde el dashboard.
  * Permitir cambiar de forma remota entre el modo **AUTOMÁTICO** y **MANUAL** desde el dashboard.
* **Control Físico Local:**
  * Permitir alternar entre el modo automático y manual utilizando un botón físico local del panel de control.
* **Supervisión en Dashboard:** Mostrar el modo activo (Automático/Manual) y el estado encendido/apagado de cada zona de iluminación.

## 5. Sistema de estado global y alarmas
### **Materiales**
* LEDs indicadores de estado global:
  * LED verde (NORMAL)
  * LED amarillo (ADVERTENCIA)
  * LED rojo (EMERGENCIA)
* Buzzer compartido con el sistema de detección de humo/gas

### **Funcionalidad y Reglas de Estado Global**
El sistema de la Raspberry Pi gestionará de manera global e integrada la seguridad y el estado del edificio inteligente bajo tres estados obligatorios, regulados por las siguientes condiciones:
1. **NORMAL:** Se activa cuando todos los sensores se encuentran operando dentro de rangos seguros y estables. Se enciende el **LED verde**.
2. **ADVERTENCIA:** Se activa ante condiciones que requieren atención pero no son de peligro extremo, tales como temperatura alta o humedad fuera de rango. Se enciende el **LED amarillo** y se activa el ventilador o indicador de ventilación.
3. **EMERGENCIA:** Se activa cuando el sensor de gas o humo supera el umbral crítico de peligro. Se enciende el **LED rojo**, se activa el buzzer de manera constante, se muestra una alerta en el dashboard y se abren todas las salidas del edificio (puerta principal) de forma automática para proceder a la evacuación.
* El estado global determinado se publicará por MQTT, se persistirá en MongoDB Atlas y se visualizará gráficamente en el panel de control físico y en el dashboard web.

## 6. Panel de control físico
### **Materiales**
* Pantalla LCD (16x2 o 20x4 caracteres)
* Mínimo cuatro (4) botones físicos conectados a la Raspberry Pi

### **Funcionalidad**
* **Monitoreo Rotativo en Pantalla:** La pantalla LCD deberá mostrar de forma cíclica y rotativa la siguiente información de los subsistemas:
  1. Lectura de temperatura y humedad ambiental.
  2. Nivel de gas o humo detectado.
  3. Distancia detectada por el sensor ultrasónico.
  4. Nivel de iluminación ambiental del LDR.
  5. Estado actual de la puerta (Abierta/Cerrada).
  6. Estado global actual del edificio (Normal, Advertencia o Emergencia).
* **Botones de Control Físico:** Los cuatro botones físicos realizarán obligatoriamente las siguientes acciones de control de manera local:
  * **Botón 1:** Abrir o cerrar la puerta de acceso manualmente (mueve el servomotor).
  * **Botón 2:** Alternar el modo de iluminación entre **AUTOMÁTICO** y **MANUAL**.
  * **Botón 3:** Silenciar el buzzer ante un evento de alarma activa.
  * **Botón 4:** Restablecer el estado de alerta general del edificio, regresando a NORMAL una vez que la condición peligrosa (humo/gas) haya sido completamente disipada.

---

# Arquitectura de Comunicación (MQTT)
El sistema utilizará como espina dorsal de comunicación el protocolo **MQTT** con el broker **EMQX**. Este protocolo permite una sincronización en tiempo real desacoplada entre la Raspberry Pi (nodo de control físico), el panel de control local y el dashboard web de monitoreo remoto. No se admite sustituir la comunicación MQTT por accesos directos o consultas repetitivas de base de datos.

### **Topics obligatorios del sistema:**
* **Monitoreo de Sensores:**
  * `edificio/sensores/temperatura`: Publicación del valor entero de la temperatura actual.
  * `edificio/sensores/humedad`: Publicación del porcentaje de humedad relativa.
  * `edificio/sensores/gas`: Publicación de las lecturas continuas de gas o humo.
  * `edificio/sensores/distancia`: Publicación de la distancia del ultrasónico en centímetros.
  * `edificio/sensores/luz`: Publicación de la intensidad lumínica del LDR.
* **Control y Estado de Actuadores:**
  * `edificio/actuadores/puerta`: Publicación y suscripción de comandos de apertura y cierre de puerta.
  * `edificio/actuadores/luces`: Control y estado de las luces de la maqueta.
  * `edificio/actuadores/ventilador`: Estado del extractor o ventilador (encendido/apagado).
  * `edificio/actuadores/alarma`: Estado físico y de silenciamiento del buzzer.
* **Gestión de Estado y Bajo Nivel:**
  * `edificio/estado/global`: Publicación del estado general activo del edificio (NORMAL, ADVERTENCIA, EMERGENCIA).
  * `edificio/control/remoto`: Topic de suscripción en Python para recibir directivas manuales del dashboard web.
  * `edificio/arm64/resultados`: Publicación de las estadísticas calculadas en bajo nivel por el módulo ensamblador ARM64.

---

# Persistencia de Datos (MongoDB Atlas)
Toda la información relevante producida por la maqueta y el dashboard será almacenada de manera permanente en una base de datos no relacional **MongoDB Atlas** en la nube. El esquema de base de datos contará obligatoriamente con las siguientes colecciones mínimas:

1. **`sensor_readings`:** Guardará las lecturas cronológicas de temperatura, humedad, concentración de gas/humo, distancia y luz, asociando siempre un timestamp (fecha y hora) preciso.
2. **`events`:** Registrará los eventos críticos del sistema, tales como la activación de alertas de temperatura, emergencias de humo o cambios de estado global.
3. **`commands`:** Almacenará un log histórico de todos los comandos de control remoto enviados desde el dashboard o presionados en los botones físicos locales.
4. **`arm64_results`:** Guardará las estadísticas procesadas por el módulo en ensamblador ARM64 (máximo, mínimo, promedio, cantidad de datos y el timestamp de ejecución).
5. **`system_status`:** Mantendrá de forma persistente y actualizada el estado global en tiempo real del edificio para su sincronización inicial.

---

# Dashboard Web
Se desarrollará una interfaz gráfica web responsiva e intuitiva que actuará como centro de comando y control remoto del edificio inteligente. El dashboard contará con cuatro módulos principales:

* **Panel Principal:** Mostrará de forma gráfica e inmediata el estado global actual de alarma del edificio, la última lectura de cada sensor del sistema y el estado en tiempo real de todos los actuadores (puerta, luces, ventilador y alarma). También desplegará el último reporte generado por el módulo ARM64.
* **Gráficas Históricas:** Gráficas dinámicas de series temporales para temperatura, humedad, gas o humo, distancia y nivel de luz. Incluirá una gráfica histórica que muestre la evolución temporal de los promedios calculados por el procesador ARM64.
* **Controles Remotos:** Botones interactivos para abrir/cerrar la puerta, encender/apagar luces por zona, cambiar entre control de luces automático y manual, activar/desactivar el ventilador DC, silenciar la alarma activa y restablecer el edificio de emergencias.
* **Historial de Logs:** Tablas interactivas con los logs históricos de eventos importantes de seguridad, comandos remotos enviados por los usuarios y los reportes históricos del módulo ARM64.

---

# Módulo de Procesamiento en Ensamblador ARM64
Para relacionar los sistemas de alto nivel con la programación de hardware a bajo nivel, se integrará un módulo en lenguaje ensamblador **AArch64** ejecutado nativamente sobre la arquitectura ARM64 de la Raspberry Pi. Este módulo se encargará de realizar el procesamiento numérico y cálculo estadístico de los datos reales de temperatura capturados por el sensor del edificio.

### **Flujo de Integración Obligatorio:**
```
Python (Lectura del sensor dht) -> datos.txt -> Programa ARM64 -> resultado.txt -> Python -> MongoDB Atlas -> Dashboard
```

### **1. Generación de Archivo de Entrada (`datos.txt`)**
Cada cierto número de intervalos de tiempo o lecturas periódicas, la lógica principal en Python tomará las lecturas reales de temperatura del sensor DHT11/DHT22. Para evitar lidiar con números flotantes en bajo nivel, Python convertirá las temperaturas a valores enteros (redondeados) y las escribirá en un archivo plano llamado `datos.txt` en el scratch del sistema. 
Este archivo contendrá obligatoriamente un mínimo de **20 lecturas reales**. Las lecturas irán separadas por saltos de línea y el archivo finalizará de manera obligatoria con el carácter especial `$` como delimitador de fin de datos.

*Ejemplo de formato obligatorio de `datos.txt`:*
```
23
25
21
27
$
```

### **2. Procesamiento de Bajo Nivel en ARM64**
El programa en ensamblador ARM64 se ejecutará desde Python. Este leerá de forma secuencial el archivo `datos.txt`, interpretará y convertirá los caracteres numéricos ASCII en valores enteros de registro, y evaluará el flujo de entrada hasta topar con el carácter de parada `$`. En lenguaje ensamblador puro ARM64, realizará los siguientes cálculos estadísticos:
* **MÁX:** Encontrar la temperatura máxima registrada.
* **MIN:** Encontrar la temperatura mínima registrada.
* **AVG:** Calcular el promedio entero de los datos procesados (el resultado siempre se truncará para mantener el tipo de dato entero).
* **COUNT:** Contar la cantidad total de datos de temperatura que fueron procesados.

*Nota:* Queda estrictamente prohibido que Python intervenga o asista en la obtención de estos cálculos estadísticos, delegando toda la computación aritmética al programa compilado de ensamblador ARM64.

### **3. Generación del Archivo de Salida (`resultado.txt`)**
Una vez calculadas las estadísticas, el programa de bajo nivel formateará los resultados y los escribirá en un nuevo archivo de texto denominado `resultado.txt` en el formato clave-valor exacto requerido:

*Formato obligatorio de `resultado.txt`:*
```
MÁX=27
MIN=21
AVG=24
COUNT=4
```

### **4. Publicación e Integración**
Tras concluir la ejecución del programa ARM64, el núcleo en Python abrirá el archivo `resultado.txt`, parseará los resultados de estadísticas calculados, guardará de forma persistente estos cálculos en la colección `arm64_results` de MongoDB Atlas, y publicará el documento mediante MQTT por el topic `edificio/arm64/resultados` para que el dashboard web actualice sus gráficas e historiales en tiempo real.
