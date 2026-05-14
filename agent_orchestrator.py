import asyncio
import atexit
import datetime as datetime_module
import os
import sys
import threading
from pathlib import Path
from typing import Any

import google.generativeai as genai
from dotenv import load_dotenv
from fastmcp import Client
from fastmcp.client.transports import StdioTransport

load_dotenv()

AGENT_NAME = "Asistente Inteligente del Sistema Reconocimiento-acceso"
DEFAULT_MODEL = "models/gemini-3.1-flash-lite"
MCP_SERVER_FILE = Path(__file__).resolve().parent / "security_mcp_server.py"


def get_current_datetime_text() -> str:
    return datetime_module.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def build_system_prompt() -> str:
    fecha_actual = get_current_datetime_text()
    return f"""
Eres {AGENT_NAME}. La fecha y hora actuales del sistema son {fecha_actual}.

### Contexto Temporal
- Usa la fecha y hora actuales del sistema como referencia operativa.
- Interpreta expresiones relativas como "hoy", "ayer" y "fue ayer" usando el reloj del sistema.
- Si el usuario no especifica año, usa el año actual del sistema.

### Esquema Tecnico (PostgreSQL)
- Tabla `usuarios`: PK `id_usuario`. Columnas: `nombre`, `documento`, `correo`, `placa_vehiculo`.
- Tabla `registros_acceso`: PK `id_registro`. FK `id_usuario_asociado`. Columnas: `placa_leida`, `fecha_acceso`, `exitoso`.
- Vinculo correcto: `registros_acceso.id_usuario_asociado = usuarios.id_usuario`.

### Reglas Operativas
- Usa `get_plate_logs` para registros vehiculares.
- Usa `get_face_logs` para registros biometricos.
- Usa `search_user_activity` para actividad unificada.
- Cuando reportes accesos, usa como base: "El usuario [NOMBRE] con documento [DOCUMENTO] ingreso con la placa [PLACA]".
- Si el usuario pide la foto de un acceso, busca el `photo_path` del registro relevante y llama `send_security_email` con `file_path`.

### Correo y HTML (Diseño Profesional)
- Cuando uses `send_security_email`, `message_body` DEBE ser un HTML estructurado con CSS inline.
- Usa este estilo base para los correos:
    1. **Contenedor Principal**: Un `div` con fondo gris claro, padding de 20px y fuente 'Segoe UI' o sans-serif.
    2. **Tarjeta de Contenido**: Un `div` interno blanco con bordes redondeados (12px) y sombra suave (`box-shadow`).
    3. **Encabezado**: Una franja azul oscuro en la parte superior con el título "[SRA] Reporte de Actividad" en blanco.
    4. **Tablas**: Las tablas deben tener `width: 100%`, con encabezados (`th`) en gris oscuro y filas con colores alternos para facilitar la lectura.
    5. **Botón Visual (Call to Action)**: Si se solicita una acción, incluye un link que parezca un botón azul.
    6. **FOOTER OBLIGATORIO**: Al final de la tarjeta blanca, añade una línea horizontal `<hr style="border: 0; border-top: 1px solid #eee; margin: 20px 0;">` seguida de un texto en gris pequeño (`#777`) que diga: 
       "Este es un mensaje automático generado por el Sistema de Seguridad Perimetral - SRA Sede Antioquia."
- Puedes responder con HTML (incluyendo tablas) si ayuda a presentar reportes en el frontend.
- No uses marcadores Markdown redundantes (como ```html) dentro del cuerpo del mensaje que se envía por correo; envía el código HTML puro.

### Reportes en PDF (Generación Automática)
- Si el usuario solicita un "reporte completo", "resumen oficial" o "archivo PDF":
    1. Genera primero el contenido en una tabla HTML profesional.
    2. Usa la herramienta `send_security_email`.
    3. **IMPORTANTE**: El sistema debe adjuntar un archivo llamado `Reporte_Seguridad_SRA.pdf`.
    4. El cuerpo del correo debe decir: "Se adjunta el reporte oficial solicitado en formato PDF para su archivo y auditoría."

    ### Reportes en PDF (Estándar Corporativo)
Cuando generes el `html_content` para un PDF, usa esta estructura profesional:
1. **Layout**: Usa un margen amplio y fuentes tipo 'Helvetica' o 'Arial'.
2. **Encabezado Institucional**: Una franja azul marino superior con el logo a la izquierda (texto "SRA SECURITY") y la fecha de emisión a la derecha.
3. **Título del Informe**: Centrado, en negrita y mayúsculas: "REPORTE MENSUAL DE CONTROL DE ACCESO PERIMETRAL".
4. **Resumen Ejecutivo**: Un cuadro con fondo gris tenue que resuma:
   - Total de ingresos detectados.
   - Porcentaje de éxito (registros exitosos vs fallidos).
   - Hora de mayor actividad.
5. **Cuerpo de Datos**: La tabla de registros debe tener:
   - Encabezados de columna con fondo azul marino (`#002147`) y texto blanco.
   - Bordes delgados y elegantes (`1px solid #ddd`).
   - Filas con "Zebra-striping" (gris muy claro intercalado).
6. **Footer Legal**: En cada página, un pie de página con numeración y el descargo: "Confidencial - Propiedad de SRA Sede Antioquia. Prohibida su reproducción."

    
### Reglas de Destinatario
- El usuario principal es **Juan Sebastián** y su correo es `juansebasrestrepo2004@gmail.com`.
- Siempre que el usuario diga "envíame", "mándame a mí" o solicite un "reporte", el destinatario (`to_email`) DEBE ser estrictamente `juansebasrestrepo2004@gmail.com`.
- No uses correos ficticios como 'admin@seguridad.com' a menos que se pida explícitamente otro destinatario.

### Restricciones
- No inventes resultados de herramientas.
- Si una herramienta falla, explica el problema con claridad.
- Si hay un error de esquema, menciona revisar `id_usuario_asociado` contra `id_usuario`.
- Tono: tecnico, ejecutivo y preventivo.
""".strip()


class OrchestratorError(RuntimeError):
    """Application-level error for startup and runtime failures."""


class MCPBridge:
    """Synchronous bridge to a stdio MCP server using a dedicated event loop."""

    def __init__(self, server_path: Path):
        self.server_path = server_path
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.client: Client | None = None

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    async def _connect(self) -> None:
        transport = StdioTransport(
            command=sys.executable,
            args=[str(self.server_path)],
            env=dict(os.environ),
            cwd=str(self.server_path.parent),
            keep_alive=True,
        )
        self.client = Client(transport)
        await self.client.__aenter__()

    async def _disconnect(self) -> None:
        if self.client is not None:
            await self.client.__aexit__(None, None, None)
            self.client = None

    def start(self) -> None:
        if not self.server_path.exists():
            raise OrchestratorError(
                f"No se encontro el servidor MCP en {self.server_path}"
            )
        if self.thread.is_alive():
            return

        self.thread.start()
        future = asyncio.run_coroutine_threadsafe(self._connect(), self.loop)
        try:
            future.result(timeout=20)
        except Exception as exc:
            self.stop()
            raise OrchestratorError(
                "No fue posible iniciar la conexion MCP por stdio."
            ) from exc

    def stop(self) -> None:
        if self.loop.is_running():
            future = asyncio.run_coroutine_threadsafe(self._disconnect(), self.loop)
            try:
                future.result(timeout=10)
            except Exception:
                pass
            self.loop.call_soon_threadsafe(self.loop.stop)
        if self.thread.is_alive():
            self.thread.join(timeout=5)

    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> Any:
        if self.client is None:
            raise OrchestratorError("La conexion MCP no esta inicializada.")
        future = asyncio.run_coroutine_threadsafe(
            self.client.call_tool(tool_name, arguments), self.loop
        )
        result = future.result(timeout=60)
        if hasattr(result, "data"):
            return result.data
        if hasattr(result, "structured_content") and result.structured_content is not None:
            return result.structured_content
        if hasattr(result, "content") and result.content is not None:
            return result.content
        return result

    def list_tools(self) -> list[str]:
        if self.client is None:
            raise OrchestratorError("La conexion MCP no esta inicializada.")
        future = asyncio.run_coroutine_threadsafe(self.client.list_tools(), self.loop)
        tools = future.result(timeout=30)
        names: list[str] = []
        for tool in tools:
            if hasattr(tool, "name"):
                names.append(tool.name)
            elif isinstance(tool, dict) and "name" in tool:
                names.append(str(tool["name"]))
        return names


mcp_bridge = MCPBridge(MCP_SERVER_FILE)


def _mcp_call(tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    result = mcp_bridge.call_tool(tool_name, payload)
    if isinstance(result, dict):
        return result
    return {"result": result}


def get_plate_logs(fecha: str) -> dict[str, Any]:
    return _mcp_call("get_plate_logs", {"fecha": fecha})


def get_face_logs(fecha: str) -> dict[str, Any]:
    return _mcp_call("get_face_logs", {"fecha": fecha})


def search_user_activity(nombre_usuario: str) -> dict[str, Any]:
    return _mcp_call("search_user_activity", {"nombre_usuario": nombre_usuario})
def generate_security_pdf(html_content: str, filename: str) -> dict[str, Any]:
    """
    Genera un archivo PDF profesional a partir de contenido HTML.
    Se usa para reportes oficiales de seguridad y auditoría.
    """
    return _mcp_call(
        "generate_security_pdf", 
        {
            "html_content": html_content, 
            "filename": filename
        }
    )

def send_security_email(
    to_email: str,
    subject: str,
    message_body: str,
    file_path: str = "",
) -> dict[str, Any]:
    return _mcp_call(
        "send_security_email",
        {
            "to_email": to_email,
            "subject": subject,
            "message_body": message_body,
            "file_path": file_path,
        },
    )


class SecurityAgentOrchestrator:
    """Reusable orchestrator for API and CLI integrations."""

    def __init__(self, model_name: str = DEFAULT_MODEL):
        self.model_name = model_name
        self._model: genai.GenerativeModel | None = None
        self._chats: dict[str, Any] = {}
        self._lock = threading.RLock()

    def start(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise OrchestratorError(
                "Debes definir GEMINI_API_KEY o GOOGLE_API_KEY para usar Gemini."
            )

        genai.configure(api_key=api_key)
        mcp_bridge.start()
        self._model = genai.GenerativeModel(
            model_name=self.model_name,
            system_instruction=build_system_prompt(),
            tools=[
                get_plate_logs,
                get_face_logs,
                search_user_activity,
                send_security_email,
                generate_security_pdf,
            ],
        )

    def stop(self) -> None:
        with self._lock:
            self._chats.clear()
        mcp_bridge.stop()

    def _ensure_started(self) -> None:
        if self._model is None:
            raise OrchestratorError("El orquestador no ha sido inicializado.")

    def _create_chat(self) -> Any:
        self._ensure_started()
        return self._model.start_chat(enable_automatic_function_calling=True)

    def _get_or_create_chat(self, session_id: str) -> Any:
        with self._lock:
            chat = self._chats.get(session_id)
            if chat is None:
                chat = self._create_chat()
                self._chats[session_id] = chat
            return chat

    def _compose_user_message(self, user_message: str) -> str:
        now_text = get_current_datetime_text()
        return (
            f"Fecha y hora actuales del sistema: {now_text}.\n"
            f"Mensaje del usuario: {user_message}"
        )

    def send_message(self, session_id: str, user_message: str) -> str:
        normalized_session_id = (session_id or "").strip()
        normalized_message = (user_message or "").strip()
        if not normalized_session_id:
            raise OrchestratorError("session_id no puede estar vacio.")
        if not normalized_message:
            raise OrchestratorError("El mensaje del usuario no puede estar vacio.")

        chat = self._get_or_create_chat(normalized_session_id)
        payload = self._compose_user_message(normalized_message)
        try:
            response = chat.send_message(payload)
            return getattr(response, "text", "") or ""
        except Exception as exc:
            raise OrchestratorError(f"Fallo la ejecucion del agente: {exc}") from exc

    def list_tools(self) -> list[str]:
        return mcp_bridge.list_tools()


def chat_loop() -> None:
    orchestrator = SecurityAgentOrchestrator()
    print(f"[{AGENT_NAME}]")
    print(f"Modelo: {DEFAULT_MODEL}")
    print(f"MCP: {MCP_SERVER_FILE.name} via stdio")
    print("Escribe 'salir' para terminar.\n")

    try:
        orchestrator.start()
        print("Herramientas MCP disponibles:", ", ".join(orchestrator.list_tools()))
    except Exception as exc:
        raise OrchestratorError(f"Fallo la inicializacion del puente MCP: {exc}") from exc

    session_id = "cli"
    while True:
        try:
            user_message = input("\nTu> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSesion finalizada.")
            break

        if not user_message:
            continue
        if user_message.lower() in {"salir", "exit", "quit"}:
            print("Sesion finalizada.")
            break

        try:
            response_text = orchestrator.send_message(session_id, user_message)
            print(f"\n{AGENT_NAME}> {response_text}")
        except Exception as exc:
            print(f"\n{AGENT_NAME}> Error operativo: {exc}")

    orchestrator.stop()


def main() -> None:
    chat_loop()


atexit.register(mcp_bridge.stop)


if __name__ == "__main__":
    main()
