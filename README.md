# Reconocimiento y Acceso 1.0

Sistema de control de acceso perimetral con enfoque multimodal. El proyecto integra reconocimiento de placas, biometria facial, monitoreo desde frontend web y un asistente de seguridad conectado por MCP para consultar actividad, generar reportes y apoyar auditorias operativas.

## Componentes principales

- `servicio_gestion_placas`: microservicio FastAPI para registro y autorizacion vehicular usando YOLO, PaddleOCR y PostgreSQL.
- `servicio_biometria_rostros`: microservicio FastAPI para registro y verificacion facial usando DeepFace, YOLO y MongoDB.
- `sra-frontend`: aplicacion React para registro, acceso, monitoreo y consumo de APIs.
- `main.py`: API FastAPI que expone el chat del asistente de seguridad.
- `agent_orchestrator.py` y `security_mcp_server.py`: integracion del agente con herramientas MCP para consultas, reportes y envio de correos.
- `docker-compose.yml`: orquestacion local de bases de datos y servicios principales.

## Funcionalidades

- Registro de usuarios por placa vehicular y por captura desde camara.
- Autorizacion de accesos con evidencia fotografica.
- Registro y verificacion biometrica facial.
- Visualizacion de logs recientes para monitoreo.
- Generacion de reportes de seguridad y soporte por chat con agente inteligente.

## Tecnologias

- Backend: FastAPI, SQLAlchemy, OpenCV.
- IA: YOLOv8, PaddleOCR, DeepFace, Gemini.
- Bases de datos: PostgreSQL y MongoDB.
- Frontend: React.
- Contenedores: Docker Compose.

## Ejecucion local

### Requisitos

- Python 3.10+ recomendado.
- Node.js 18+ recomendado.
- Docker y Docker Compose.

### Variables de entorno

Configura un archivo `.env` local con las credenciales necesarias. Este archivo esta excluido del control de versiones mediante `.gitignore`.

Variables usadas por el proyecto:

- `GEMINI_API_KEY` o `GOOGLE_API_KEY`
- Credenciales y cadenas de conexion requeridas por los servicios auxiliares

### Inicio rapido

1. Levantar bases de datos y servicios con `docker-compose up --build`.
2. Iniciar el frontend en `sra-frontend` con `npm install` y `npm start` si no se ejecuta desde contenedor.
3. Ejecutar la API del asistente con `python main.py`.

## Estructura general

```text
.
|-- servicio_gestion_placas/
|-- servicio_biometria_rostros/
|-- sra-frontend/
|-- main.py
|-- agent_orchestrator.py
|-- security_mcp_server.py
|-- docker-compose.yml
```

## Objetivo del proyecto

Centralizar el control de acceso de personas y vehiculos en una sola plataforma, combinando vision por computador, biometria y herramientas de asistencia operativa para mejorar trazabilidad, respuesta y auditoria.
