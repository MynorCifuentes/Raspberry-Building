# Documentación de entrega

Universidad de San Carlos de Guatemala  
Facultad de Ingeniería · Ingeniería en Ciencias y Sistemas  
Arquitectura de Computadores y Ensambladores 1 · Proyecto 1 · 2S 2026

**Título:** Edificio Inteligente IoT con Raspberry Pi ARM64

Esta carpeta contiene el informe y los diagramas exigidos en el enunciado (sección 4.4): documentación técnica, diagrama de arquitectura, diagrama de conexiones físicas y flujo Python–ARM64, más el manual de demostración y las evidencias del módulo ensamblador.

| Archivo | Entregable del enunciado |
|---|---|
| [informe-tecnico.md](informe-tecnico.md) | Informe: arquitectura, subsistemas, modelo de datos, MQTT, ARM64 y decisiones de diseño |
| [diagrama-arquitectura.md](diagrama-arquitectura.md) | Diagrama de arquitectura |
| [diagrama-conexiones.md](diagrama-conexiones.md) | Diagrama de conexiones físicas (GPIO BCM) |
| [diagrama-flujo-arm64.md](diagrama-flujo-arm64.md) | Flujo Python → `datos.txt` → ARM64 → `resultado.txt` → MongoDB → dashboard |
| [evidencias-arm64.md](evidencias-arm64.md) | Prueba independiente, compilación, ejecución, GDB e integración |
| [manual-de-uso.md](manual-de-uso.md) | Cómo arrancar el sistema y qué demostrar en la calificación |

El código fuente vive en la raíz del repositorio. El README principal es [../README.md](../README.md).

La plantilla de variables de entorno (sin secretos) es [../Backend/env.example](../Backend/env.example). El archivo real `Backend/.env` no se versiona.
