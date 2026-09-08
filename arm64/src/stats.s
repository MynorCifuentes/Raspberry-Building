// ==========================================
// Módulo: Procesamiento Estadístico ARM64
// Autor: @mynorcifuentes
// Curso: Arquitectura de Computadores y Ensambladores 1
// ==========================================

.global _start

.section .data

filename:   .asciz "datos.txt"
out_file:   .asciz "resultado.txt"

lbl_max:    .asciz "MÁX="
lbl_min:    .asciz "MIN="
lbl_avg:    .asciz "AVG="
lbl_cnt:    .asciz "COUNT="
newline:    .asciz "\n"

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

    // Se guarda el File Descriptor (FD) en x19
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
    mov w9, #0          // w9  = flag: 1 si hay dígitos pendientes del número actual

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
    mov w9, #1          // Marcamos que hay un número en curso
    
    // Matemática base 10: w11 = (w11 * 10) + w16
    mov w17, #10        
    mul w11, w11, w17   // Multiplicar el acumulado por 10
    add w11, w11, w16   // Sumarle el nuevo dígito
    
    b parse_loop        // Volver arriba para leer el siguiente byte

process_number:
    // Al llegar aquí, w11 tiene el número real entero (Ej. 25)
    // Ignorar líneas vacías (doble \n sin dígitos)
    cmp w9, #0
    b.eq parse_loop
    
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
    mov w9, #0          // Limpiar flag de dígitos pendientes
    b parse_loop        // Volver a leer la siguiente línea

finish_parse:
    // Si el archivo termina en "27$" sin \n antes del $, procesar el último número
    cmp w9, #0
    b.eq calc_avg
    add w15, w15, #1
    add w14, w14, w11
    cmp w11, w12
    ble finish_check_min
    mov w12, w11
finish_check_min:
    cmp w15, #1
    b.ne finish_compare_min
    mov w13, w11
    b calc_avg
finish_compare_min:
    cmp w11, w13
    bge calc_avg
    mov w13, w11

calc_avg:
    // ---------------------------------------------------------
    // 5. CÁLCULO DEL PROMEDIO (AVG) — proteger división por cero
    // ---------------------------------------------------------
    mov w18, #0         // AVG por defecto si COUNT == 0
    cmp w15, #0
    b.eq prepare_output
    udiv w18, w14, w15  // w18 = SUMA(w14) / COUNT(w15)

prepare_output:
    // ---------------------------------------------------------
    // 6. PREPARAR EL BUFFER DE SALIDA (out_buffer)
    // ---------------------------------------------------------
    ldr x20, =out_buffer // x20 será nuestro puntero de escritura

    // --- Escribir "MÁX=" ---
    ldr x1, =lbl_max
    bl copy_string       // Llamar subrutina para copiar texto
    mov w0, w12          // Cargar el valor del MÁXIMO en w0
    bl itoa              // Convertir número a ASCII
    ldr x1, =newline
    bl copy_string       // Agregar salto de línea

    // --- Escribir "MIN=" ---
    ldr x1, =lbl_min
    bl copy_string
    mov w0, w13          // Cargar el valor del MÍNIMO en w0
    bl itoa
    ldr x1, =newline
    bl copy_string

    // --- Escribir "AVG=" ---
    ldr x1, =lbl_avg
    bl copy_string
    mov w0, w18          // Cargar el valor del PROMEDIO en w0
    bl itoa
    ldr x1, =newline
    bl copy_string

    // --- Escribir "COUNT=" ---
    ldr x1, =lbl_cnt
    bl copy_string
    mov w0, w15          // Cargar el valor del COUNT en w0
    bl itoa
    ldr x1, =newline
    bl copy_string

    // ---------------------------------------------------------
    // 7. CREAR Y ESCRIBIR EL ARCHIVO "resultado.txt"
    // ---------------------------------------------------------
    // Calcular cuántos bytes escribimos en total en out_buffer
    ldr x1, =out_buffer
    sub x21, x20, x1     // x21 = Tamaño total del texto a escribir

    // Syscall 56: openat (Para crear/escribir resultado.txt)
    mov x8, #56
    mov x0, #-100        // AT_FDCWD
    ldr x1, =out_file    // "resultado.txt"
    // Banderas: O_WRONLY(1) | O_CREAT(64) | O_TRUNC(512) = 577
    mov x2, #577         
    // Modo: 0644 (Permisos de lectura/escritura) en octal es 420 en decimal
    mov x3, #420         
    svc #0
    mov x19, x0          // Guardar el FD del nuevo archivo

    // Syscall 64: write
    mov x8, #64
    mov x0, x19          // El FD de resultado.txt
    ldr x1, =out_buffer  // Texto a escribir
    mov x2, x21          // Cantidad de bytes
    svc #0

    // Syscall 57: close
    mov x8, #57
    mov x0, x19
    svc #0

    // Syscall 93: exit
    mov x8, #93
    mov x0, #0
    svc #0

// =========================================================
// SUBRUTINAS DE APOYO (Funciones)
// =========================================================

// Subrutina: copy_string
// Copia una cadena desde x1 hacia el buffer en x20
copy_string:
    ldrb w2, [x1], #1
    cbz w2, end_copy_string // Si es nulo (0), termina
    strb w2, [x20], #1      // Escribir en out_buffer y avanzar puntero
    b copy_string
end_copy_string:
    ret

// Subrutina: itoa (Integer to ASCII)
// Convierte el número entero en w0 a texto y lo guarda en x20
itoa:
    ldr x2, =num_buffer
    add x2, x2, #15         // Apuntar al final del buffer temporal
    mov w3, #10             // Divisor = 10
itoa_loop:
    udiv w4, w0, w3         // w4 = w0 / 10
    msub w5, w4, w3, w0     // w5 = w0 % 10 (Residuo)
    add w5, w5, #48         // Convertir a código ASCII ('0' = 48)
    strb w5, [x2]           // Guardar dígito
    sub x2, x2, #1          // Retroceder puntero
    mov w0, w4              // Actualizar w0 con el cociente
    cbnz w0, itoa_loop      // Si el cociente no es 0, seguir dividiendo
itoa_write:
    add x2, x2, #1          // Ajustar puntero al primer dígito extraído
itoa_write_loop:
    ldrb w5, [x2], #1       // Leer del buffer temporal
    strb w5, [x20], #1      // Escribir en out_buffer final
    ldr x6, =num_buffer
    add x6, x6, #16
    cmp x2, x6              // Comprobar si ya escribimos todos los dígitos
    b.ne itoa_write_loop
    ret
