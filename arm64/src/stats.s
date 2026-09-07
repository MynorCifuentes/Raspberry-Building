// ==========================================
// Módulo: Procesamiento Estadístico ARM64
// Autor: @mynorcifuentes
// Curso: Arquitectura de Computadores y Ensambladores 1
// ==========================================

.global _start

.section .data

filename:   .asciz "datos.txt"
out_file:   .asciz "resultado.txt"

lbl_max:    .asciz "MAX="
lbl_max:    .asciz "MIN="
lbl_max:    .asciz "AVG="
lbl_max:    .asciz "COUNT="
lbl_max:    .asciz "\n"

.section .bss
buffer:     .skip 1024             // Buffer de 1024 bytes para la lectura
out_buffer: .skip 1024             // Buffer para el texto final
num_buffer: .skip 16               // Temporal para invertir los numeros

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
    // 4. LÓGICA DE PROCESAMIENTO (ASCII a Entero y Estadísticas)
    // ---------------------------------------------------------
    
    ldr x10, =buffer    // x10 = Puntero al inicio de nuestro texto en memoria
    
    // Inicialización de registros de resultados (Usamos 'w' porque son enteros de 32 bits)
    mov w11, #0         // w11 = Acumulador temporal para formar el número actual
    mov w12, #0         // w12 = MÁXIMO (Inicia en 0)
    mov w13, #0         // w13 = MÍNIMO (Lo ajustaremos con la primera lectura)
    mov w14, #0         // w14 = SUMA TOTAL (Para el promedio)
    mov w15, #0         // w15 = COUNT (Cantidad total de lecturas)

parse_loop:
    ldrb w16, [x10], #1 // Leer 1 byte (carácter) y avanzar el puntero x10
    
    // Verificar si es el final del archivo '$' (Código ASCII 36)
    cmp w16, #36        
    b.eq finish_parse   // Si es '$', saltar al final del bucle

    // Verificar si es un salto de línea '\n' (Código ASCII 10)
    cmp w16, #10        
    b.eq process_number // Si es '\n', ya terminamos de leer un número completo

    // Si no es '$' ni '\n', asumimos que es un dígito del '0' al '9'.
    // Convertir de carácter ASCII a valor matemático (Ej. '5' (53) - '0' (48) = 5)
    sub w16, w16, #48   
    
    // Matemática base 10: w11 = (w11 * 10) + w16
    mov w17, #10        
    mul w11, w11, w17   // Multiplicar el acumulado por 10
    add w11, w11, w16   // Sumarle el nuevo dígito
    
    b parse_loop        // Volver arriba para leer el siguiente byte

process_number:
    // Al llegar aquí, w11 tiene el número real entero (Ej. 25)
    
    add w15, w15, #1    // COUNT++ (Sumar 1 a la cantidad de datos)
    add w14, w14, w11   // SUMA = SUMA + w11

    // Comprobar MÁXIMO
    cmp w11, w12        
    ble check_min       // Si w11 <= MÁXIMO, saltar y no actualizar
    mov w12, w11        // Si es mayor, actualizar MÁXIMO

check_min:
    // Si es el primer dato (COUNT == 1), forzamos que sea el mínimo inicial
    cmp w15, #1
    b.ne compare_min
    mov w13, w11        // El primer dato es nuestro MÍNIMO inicial
    b reset_temp

compare_min:
    // Comprobar MÍNIMO
    cmp w11, w13        
    bge reset_temp      // Si w11 >= MÍNIMO, saltar y no actualizar
    mov w13, w11        // Si es menor, actualizar MÍNIMO

reset_temp:
    mov w11, #0         // Reiniciar el acumulador a 0 para el próximo número
    b parse_loop        // Volver a leer la siguiente línea

finish_parse:
    // ---------------------------------------------------------
    // 5. CÁLCULO DEL PROMEDIO FINAL
    // ---------------------------------------------------------
    // La instrucción UDIV hace división entera sin signo: w18 = SUMA / COUNT
    udiv w18, w14, w15  

    // =========================================================
    // RESUMEN DE REGISTROS AL TERMINAR:
    // w12 = MÁXIMO
    // w13 = MÍNIMO
    // w18 = PROMEDIO (AVG truncado, como pide la rúbrica)
    // w15 = COUNT
    // =========================================================

    // ---------------------------------------------------------
    // 5. Salida limpia (Syscall 93: exit)
    // ---------------------------------------------------------
    mov x8, #93             // Syscall: exit
    mov x0, #0              // Retornar 0 (sin errores)
    svc #0