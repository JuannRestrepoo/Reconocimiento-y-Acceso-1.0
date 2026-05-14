import re
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent_orchestrator import OrchestratorError, SecurityAgentOrchestrator

FRONTEND_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
SESSION_COOKIE_NAME = "sra_chat_session"
MAX_SESSION_MESSAGES = 20
chat_sessions: dict[str, list[dict[str, str]]] = {}


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    message: str
    contains_html: bool


agent_orchestrator = SecurityAgentOrchestrator()


def contains_html_markup(text: str) -> bool:
    return bool(re.search(r"<(table|div|tr|td|th|p|br|strong|h[1-6])\b", text, re.IGNORECASE))


def build_contextual_message(session_id: str, user_message: str) -> str:
    history = chat_sessions.get(session_id, [])
    if not history:
        return user_message

    history_lines = []
    for item in history[-MAX_SESSION_MESSAGES:]:
        role = item.get("role", "unknown").upper()
        content = item.get("content", "").strip()
        if content:
            history_lines.append(f"{role}: {content}")

    serialized_history = "\n".join(history_lines)
    return (
        "Contexto reciente de la conversacion:\n"
        f"{serialized_history}\n\n"
        "Nuevo mensaje del usuario:\n"
        f"{user_message}"
    )


def append_session_message(session_id: str, role: str, content: str) -> None:
    history = chat_sessions.setdefault(session_id, [])
    history.append({"role": role, "content": content})
    if len(history) > MAX_SESSION_MESSAGES:
        chat_sessions[session_id] = history[-MAX_SESSION_MESSAGES:]


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        agent_orchestrator.start()
        yield
    finally:
        agent_orchestrator.stop()


app = FastAPI(
    title="SRA Agent API",
    description="Puente FastAPI entre el frontend React y el agente con MCP.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request_body: ChatRequest, request: Request, response: Response) -> ChatResponse:
    user_message = request_body.message.strip()
    if not user_message:
        raise HTTPException(status_code=400, detail="El mensaje no puede estar vacio.")

    session_id = (
        (request_body.session_id or "").strip()
        or request.cookies.get(SESSION_COOKIE_NAME)
        or str(uuid.uuid4())
    )
    contextual_message = build_contextual_message(session_id, user_message)

    try:
        assistant_message = agent_orchestrator.send_message(session_id, contextual_message)
    except OrchestratorError as exc:
        detail = (
            "El asistente de seguridad no esta disponible temporalmente. "
            "Verifica el servidor MCP e intenta de nuevo."
        )
        print(f"ERROR /api/chat: {exc}")
        raise HTTPException(status_code=503, detail=detail) from exc
    except Exception as exc:
        print(f"ERROR /api/chat no controlado: {exc}")
        raise HTTPException(
            status_code=503,
            detail="No fue posible procesar el mensaje en este momento.",
        ) from exc

    append_session_message(session_id, "user", user_message)
    append_session_message(session_id, "assistant", assistant_message)

    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        httponly=True,
        samesite="lax",
    )
    return ChatResponse(
        session_id=session_id,
        message=assistant_message,
        contains_html=contains_html_markup(assistant_message),
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=False)
