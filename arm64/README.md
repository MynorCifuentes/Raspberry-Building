# Módulo ARM64

Estadísticas de temperatura en ensamblador AArch64. El cálculo de MAX, MIN, AVG y COUNT **no** está en Python.

| Archivo | Uso |
|---|---|
| `src/stats.s` | Código fuente |
| `Makefile` | `as -g` + `ld` |
| `tests/datos.txt` | Entrada conocida (23, 25, 21, 27, `$`) |
| `tests/resultado_esperado.txt` | Salida obligatoria de esa entrada |
| `gdb.cmd` | Script de depuración |

```bash
make
make test
cp tests/datos.txt datos.txt
gdb -batch -x gdb.cmd ./arm64_stats
```

Documentación de entrega: [../docs/evidencias-arm64.md](../docs/evidencias-arm64.md) y [../docs/diagrama-flujo-arm64.md](../docs/diagrama-flujo-arm64.md).
