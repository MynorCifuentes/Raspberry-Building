#Arquitectura de Computadores y Ensambladores 1
AS = as
LD = ld

# Rutas de carpetas
SRC_DIR = src
TEST_DIR = tests

# Objetivo principal por defecto
all: arm64_stats

#ejecutable final
arm64_stats: stats.o
	$(LD) -o arm64_stats stats.o

# Proceso de ensamblado: busca el código en la carpeta src/
# Mantenemos la bandera -g para generar símbolos para GDB
stats.o: $(SRC_DIR)/stats.s
	$(AS) -g -o stats.o $(SRC_DIR)/stats.s

# Regla útil para ti: compila, copia el archivo de prueba y ejecuta
test: arm64_stats
	@echo "--- Iniciando prueba local ---"
	cp $(TEST_DIR)/datos.txt .
	./arm64_stats
	@echo "--- Prueba finalizada. Revisa resultado.txt si ya implementaste la escritura ---"

# Limpieza profunda de los archivos binarios y temporales con make clean
clean:
	rm -f *.o arm64_stats datos.txt resultado.txt