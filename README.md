# ErgoSense

ErgoSense es una aplicación de escritorio para Windows que monitorea el tiempo de uso del computador, recomienda una pausa cada 60 minutos de actividad y permite controlar el equipo con gestos de la mano y comandos de voz, además de macros personalizadas. La información de cada cuenta se guarda en un servidor propio, por lo que está disponible en cualquier computador.

Proyecto de título (Capstone PTY4614) de Ingeniería en Informática, Duoc UC, sede Valparaíso. Equipo 17.

> ErgoSense no realiza diagnósticos médicos ni detecta fatiga: monitorea la actividad de uso y entrega recordatorios y alternativas de interacción.

## Funcionalidades

| Módulo | Qué hace |
|---|---|
| Monitoreo de actividad | Registra el instante de la última interacción de teclado o mouse, sin guardar qué tecla se presionó. Avisa a los 60 minutos de actividad y registra las pausas por inactividad. |
| Control con la mano | Con la cámara y MediaPipe: mover el cursor, click izquierdo y derecho, arrastrar, scroll y confirmar con Enter (gesto OK). |
| Control por voz | Comandos predefinidos reconocidos sin internet con Vosk, y dictado de texto con Whisper. |
| Macros | Secuencias de acciones (abrir URL o aplicación, presionar teclas, escribir texto, click) que se ejecutan con una frase o un gesto. |
| Cuentas y servidor | Registro e inicio de sesión, configuración, sesiones de uso, pausas, macros y aplicaciones guardadas en PostgreSQL mediante una API REST. Tolera pérdidas temporales de conexión. |

## Tecnologías

| Capa | Tecnología | Versión |
|---|---|---|
| Frontend (aplicación de escritorio) | Python | 3.12 |
| | PySide6 (Qt) | 6.11.2 |
| | MediaPipe (Hand Landmarker) y OpenCV | 1.1.1 y 5.0.0 |
| | Vosk, con el modelo `vosk-model-small-es-0.42` | 0.3.45 |
| | faster-whisper (dictado) | 1.2.1 |
| | sounddevice y webrtcvad-wheels (audio) | 0.5.6 y 2.0.14 |
| | pynput (teclado y mouse) | 1.8.2 |
| | httpx (cliente HTTP) y keyring (credenciales de Windows) | 0.28.1 y 25.7.0 |
| Backend (API REST) | FastAPI y Uvicorn | 0.143.0 y 0.54.0 |
| | SQLAlchemy y Alembic (migraciones) | 2.1.4 y 1.20.0 |
| | Pydantic Settings | 2.15.0 |
| | PyJWT y bcrypt (autenticación) | 2.15.1 y 5.0.0 |
| | psycopg (conector PostgreSQL) | 3.3.6 |
| Base de datos | PostgreSQL | 16 |
| Infraestructura | Docker y Docker Compose (imagen `python:3.12-slim`) | — |
| | PyInstaller (versión portable para Windows) | 6.22.3 |
| | GitHub Actions (integración continua) | — |
| Herramientas | uv (dependencias y entornos) | 0.12 |
| | pytest y pytest-cov | 9.1.1 y 7.1.0 |
| | Ruff (estilo y análisis estático) | 0.16 |
| | Git y GitHub | — |

Las versiones exactas están fijadas en `uv.lock` de cada proyecto. Todas las tecnologías son gratuitas.

## Arquitectura

ErgoSense usa una arquitectura cliente-servidor de tres niveles:

1. **Aplicación de escritorio** (monolito modular): concentra el hardware (teclado, mouse, cámara y micrófono). Las imágenes y el audio se procesan solo en el equipo y nunca se envían al servidor.
2. **API REST** (FastAPI), organizada en capas: rutas, servicios, repositorios y modelos. Obtiene el usuario siempre desde el token.
3. **Base de datos PostgreSQL**, accesible solo desde la API.

El detalle está en el [Documento de arquitectura](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Documento de arquitectura.docx>), el [Modelo de datos](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Modelo de datos.docx>) y los [Diagramas UML](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Diagramas UML.docx>).

## Ejecución local

Requisitos: Windows 10 u 11 de 64 bits, [Docker Desktop](https://www.docker.com/products/docker-desktop/) y [uv](https://docs.astral.sh/uv/) (`winget install --id=astral-sh.uv -e`). Cámara y micrófono son opcionales.

```powershell
# 1. Servidor: desde "Fase 2/Evidencias Proyecto/Evidencias de sistema/Aplicación"
Copy-Item .env.example .env        # luego cambiar POSTGRES_PASSWORD y JWT_SECRET
docker compose up -d --build

# 2. Aplicación de escritorio: desde la carpeta desktop
$env:UV_PROJECT_ENVIRONMENT = "C:\venvs\ergosense-desktop"   # fuera de OneDrive
uv sync
uv run ergosense
```

La API queda en `http://127.0.0.1:8000/api/v1` y su documentación interactiva en `http://127.0.0.1:8000/docs`. La instalación completa, la versión portable para Windows, la configuración y el despliegue están en el [Manual técnico](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Manual técnico.docx>).

## Pruebas

```powershell
uv run pytest --cov      # desde desktop o desde server
uv run ruff check
```

Hay pruebas unitarias, de integración, de seguridad y de rendimiento (`desktop/tests/performance` y `server/tests/test_rendimiento.py`). GitHub Actions las ejecuta en cada cambio: el escritorio en Windows y el servidor en Ubuntu. Los casos manuales y sus resultados están en el [Plan de pruebas](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Plan de pruebas.docx>) y el [Registro de pruebas](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Registro de pruebas.docx>).

## Metodología

El proyecto se desarrolla con **Scrum**, en seis Sprints que entregan un incremento funcional cada uno:

| Sprint | Incremento |
|---|---|
| 01 | Monitoreo de actividad y aviso de pausa. |
| 02 | Servidor, cuentas y persistencia de datos. |
| 03 | Control mediante gestos y configuración. |
| 04 | Control por voz e interfaz. |
| 05 | Macros personalizadas, persistencia integrada y pérdida de conexión. |
| 06 | Integración final, pruebas, estabilidad y distribución para Windows. |

Artefactos: [Product Vision](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Product vision.rtf>), [Product Backlog](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Product Backlog.docx>), [Sprint Backlogs](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Sprint Backlogs>), [Definition of Done](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Definition of Done.docx>) y [Retrospectivas](<Fase 2/Evidencias Proyecto/Evidencias de documentación/Retrospectivas>). Cada integrante trabaja en su rama y los cambios pasan a `dev` mediante pull requests revisados por el otro integrante; `dev` pasa a `main` al cerrar cada Sprint.

## Integrantes y roles

| Integrante | Rol | Responsabilidades principales |
|---|---|---|
| Bastián Darío Pino Caldera | Desarrollador de la aplicación de escritorio | Monitoreo de actividad y avisos (Sprint 01), control mediante gestos y configuración (Sprint 03), macros, persistencia integrada y pérdida de conexión (Sprint 05), y rediseño de la interfaz. |
| Alejandro Javier Silva San Martín | Desarrollador del servidor, la voz y la integración | Servidor, API, base de datos y Docker (Sprint 02), control por voz e interfaz (Sprint 04), e integración final, dictado y distribución para Windows (Sprint 06). |

Ambos integrantes participan en el levantamiento de requisitos, el diseño de la arquitectura, las pruebas, la documentación y la revisión de los pull requests del otro.

Docente: Maria Cobo.

## Estructura del repositorio

```text
Fase 1/                         Evidencias de la definición del proyecto
Fase 2/
├── Evidencias Grupales/        Guías e informes de avance y final
├── Evidencias Individuales/    Diarios y autoevaluaciones
└── Evidencias Proyecto/
    ├── Evidencias de documentación/   Scrum, arquitectura, modelo de datos, UML, pruebas y manual técnico
    └── Evidencias de sistema/Aplicación/
        ├── desktop/            Aplicación de escritorio (PySide6)
        ├── server/             API REST (FastAPI), migraciones y pruebas
        ├── docker-compose.yml  API y PostgreSQL
        └── .env.example        Variables del servidor
Fase 3/                         Presentación final y evidencias individuales
.github/workflows/              Integración continua y paquete para Windows
```

Cada proyecto tiene su propio README con el detalle: [aplicación de escritorio](<Fase 2/Evidencias Proyecto/Evidencias de sistema/Aplicación/desktop/README.md>) y [servidor](<Fase 2/Evidencias Proyecto/Evidencias de sistema/Aplicación/server/README.md>).
