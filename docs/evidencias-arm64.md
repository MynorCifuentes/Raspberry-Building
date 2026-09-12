# Evidencias del módulo ARM64

Programa: `arm64/src/stats.s`  
Herramientas: `as`, `ld`, `make`, `gdb`  
Plataforma: Raspberry Pi 5, Linux aarch64  

Python **no** calcula las estadísticas. Esta evidencia cubre la prueba aislada exigida por el enunciado: entrada conocida, compilación, ejecución, salida y depuración GDB.

## 1. Archivo de prueba conocido

`arm64/tests/datos.txt`:

```
23
25
21
27
$
```

Cálculo esperado (solo para verificar el binario, no se usa en producción):

- MAX = 27  
- MIN = 21  
- SUM = 96  
- COUNT = 4  
- AVG = 96 / 4 = **24** (división entera)

La salida obligatoria está también en `arm64/tests/resultado_esperado.txt`.

## 2. Compilación

Desde la Raspberry Pi, en el clon del repo:

```bash
cd arm64
make clean
make
ls -l arm64_stats stats.o
file arm64_stats
```

Salida esperada de `file`:

```
arm64_stats: ELF 64-bit LSB executable, ARM aarch64, version 1 (SYSV), statically linked, not stripped
```

`make` usa `as -g -o stats.o src/stats.s` y `ld -o arm64_stats stats.o`. `-g` deja símbolos para GDB.

El binario no se sube a git (`.gitignore`: `arm64_stats`). Hay que compilarlo en la Pi.

## 3. Ejecución independiente

```bash
cd arm64
make test
```

El Makefile copia `tests/datos.txt` a `datos.txt` (cwd `arm64/`), ejecuta `./arm64_stats` y muestra `resultado.txt`.

Salida esperada:

```
--- Iniciando prueba local ---
--- resultado.txt ---
MÁX=27
MIN=21
AVG=24
COUNT=4
--- Prueba finalizada ---
```

Equivalente manual:

```bash
cd arm64
cp tests/datos.txt datos.txt
./arm64_stats
cat resultado.txt
diff -u tests/resultado_esperado.txt resultado.txt
```

`diff` sin salida significa que el formato y los valores coinciden con el enunciado.

## 4. Depuración con GDB

El binario se abre, lee `datos.txt` del directorio actual, recorre el buffer y deja:

| Registro | Significado tras `calc_avg` | Valor con la prueba |
|---|---|---|
| `w12` | máximo | 27 |
| `w13` | mínimo | 21 |
| `w14` | suma | 96 |
| `w15` | COUNT | 4 |
| `w18` | AVG (después de `udiv`) | 24 |

### Sesión completa

```bash
cd arm64
cp tests/datos.txt datos.txt
gdb ./arm64_stats
```

Dentro de GDB:

```
(gdb) set pagination off
(gdb) break calc_avg
(gdb) run
```

Al parar en `calc_avg` los cuatro números ya están procesados:

```
(gdb) info registers w12 w13 w14 w15
```

Valores:

```
w12  0x1b  27
w13  0x15  21
w14  0x60  96
w15  0x4   4
```

Promedio:

```
(gdb) break prepare_output
(gdb) continue
(gdb) info registers w18
```

```
w18  0x18  24
```

Inspección del buffer de entrada (ASCII de `datos.txt`):

```
(gdb) x/s &buffer
```

Debe verse `23\n25\n21\n27\n$`.

Syscalls de archivo (puntos de ruptura opcionales):

```
(gdb) break _start
(gdb) run
(gdb) stepi
```

En `_start` el primer bloque carga `x8 = 56` (`openat`). Después `x8 = 63` (`read`), `x8 = 57` (`close`). Al final `x8 = 64` (`write` de `resultado.txt`) y `x8 = 93` (`exit`).

Salir:

```
(gdb) continue
(gdb) quit
```

### Script no interactivo

`arm64/gdb.cmd` reproduce lo mismo:

```bash
cd arm64
cp tests/datos.txt datos.txt
gdb -batch -x gdb.cmd ./arm64_stats
cat resultado.txt
```

Debe imprimir COUNT=4, SUM=96, MAX=27, MIN=21, AVG=24 y generar `resultado.txt` correcto.

## 5. Integración con Python, MongoDB y dashboard

Precondición: `cd arm64 && make` y Backend con `MONGO_URI` válido.

1. Arrancar `python3 main.py --with-sensores` (venv activo).
2. Esperar al menos 20 lecturas de temperatura del DHT22 (~ un minuto de Backend a 5 s/ciclo, más el hardware a 1 s).
3. En consola del Backend:

```
[ARM64] datos.txt escrito (20 lecturas) -> .../arm64/datos.txt
[ARM64] OK MAX=... MIN=... AVG=... COUNT=20
[MONGO] Resultado ARM64 guardado: MAX=... MIN=... AVG=... C=20
[MQTT] Resultado ARM64 publicado: MÁX=...
```

4. `cat arm64/datos.txt` debe mostrar 20 enteros y `$` (lecturas del DHT, no el archivo de 4 líneas de prueba).
5. `cat arm64/resultado.txt` con `COUNT=20` y MAX/MIN/AVG coherentes con esas líneas.
6. Atlas: colección `arm64_results`.
7. Dashboard: caja “Último resultado ARM64” y pestaña de histórico / gráfica de promedio.

Si COUNT no es 20, el binario no se ejecutó o había menos de 20 temperaturas válidas.

## 6. Restricción cumplida

| Paso | Quién |
|---|---|
| Lectura DHT22 | Python (`sensores/main.py`) |
| Entero y `datos.txt` | Python (`arm64_handler.py`) |
| MAX, MIN, AVG, COUNT | **AArch64** (`stats.s`) |
| `resultado.txt` | **AArch64** |
| MongoDB + MQTT + dashboard | Python |

No hay `max()` / promedio de Python sobre el lote publicado.
