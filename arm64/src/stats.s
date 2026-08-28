// ==========================================
// Módulo: Procesamiento Estadístico ARM64
// Autor: @mynorcifuentes
// Curso: Arquitectura de Computadores y Ensambladores 1
// ==========================================

.global _start

.section .data
// Importate que sea donde se ejecuta
filename:   .asciz "datos.txt"     

.section .bss
buffer:     .skip 1024             // Buffer de 1024 bytes para la lectura

.section .text
_start:
    // ---------------------------------------------------------
    // 1. Abrir "datos.txt" (Syscall 56: openat)
    // ---------------------------------------------------------
    mov x8, #56             // Syscall: openat
    mov x0, #-100           // AT_FDCWD (Directorio actual)
    ldr x1, =filename       // Puntero al nombre "datos.txt"
    mov x2, #0              // Bandera: O_RDONLY (Solo lectura)
    mov x3, #0              // Modo (0)
    svc #0                  // Ejecutar syscall

    // Guardamos el File Descriptor (FD) en x19
    mov x19, x0             

    // ---------------------------------------------------------
    // 2. Leer el archivo (Syscall 63: read)
    // ---------------------------------------------------------
    mov x8, #63             // Syscall: read
    mov x0, x19             // Pasamos el FD que guardamos en x19
    ldr x1, =buffer         // Puntero a nuestro espacio de memoria en .bss
    mov x2, #1024           // Leer un máximo de 1024 bytes
    svc #0                  // Ejecutar syscall

    // En x0 queda guardada la cantidad de bytes que realmente se leyeron.
    // El texto ahora vive en 'buffer'.

    // ---------------------------------------------------------
    // 3. Cerrar "datos.txt" (Syscall 57: close)
    // ---------------------------------------------------------
    mov x8, #57             // Syscall: close
    mov x0, x19             // Pasamos el FD original
    svc #0

    // ---------------------------------------------------------
    // 4. AQUÍ INICIA LA LOGICA
    // ---------------------------------------------------------
    // TODO:
    // - Cargar la dirección de 'buffer' en un registro (ej. x10).
    // - Leer byte por byte iterando sobre esa memoria.
    // - Detenerse al encontrar el delimitador '$'.
    // - Convertir de texto ASCII a enteros y realizar cálculos.

    // ---------------------------------------------------------
    // 5. Salida limpia (Syscall 93: exit)
    // ---------------------------------------------------------
    mov x8, #93             // Syscall: exit
    mov x0, #0              // Retornar 0 (sin errores)
    svc #0