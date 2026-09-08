# Arquitectura de Computadores y Ensambladores 1
# Compilar SOLO en Raspberry Pi (Linux aarch64). Usa syscalls de Linux.
AS = as
LD = ld

SRC_DIR = src
TEST_DIR = tests

.PHONY: all test clean

all: arm64_stats

arm64_stats: stats.o
	$(LD) -o arm64_stats stats.o

stats.o: $(SRC_DIR)/stats.s
	$(AS) -g -o stats.o $(SRC_DIR)/stats.s

# Compila, copia datos de prueba y ejecuta (cwd = carpeta arm64/)
test: arm64_stats
	@echo "--- Iniciando prueba local ---"
	cp $(TEST_DIR)/datos.txt .
	./arm64_stats
	@echo "--- resultado.txt ---"
	@cat resultado.txt
	@echo "--- Prueba finalizada ---"

clean:
	rm -f *.o arm64_stats datos.txt resultado.txt
