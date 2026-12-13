from __future__ import annotations

import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from pydantic import BaseModel, Field

from . import db
from .ai import AIConfigurationError, AIProviderError, generate_story, get_ai_status
from .media.registry import capabilities as media_capabilities
from .story import make_srt, validate_story_input

load_dotenv()


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="NOX CODE API", version="0.3.0", lifespan=lifespan)
BASE = Path(__file__).parent
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
SESSION_COOKIE = "nox_session"
login_attempts: defaultdict[str, deque[float]] = defaultdict(deque)
CSRF_TOKENS: dict[str, str] = {}


class LoginBody(BaseModel):
    username: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=1, max_length=1000)


class ProjectCreate(BaseModel):
    title: str = Field(default="Nuevo proyecto", min_length=1, max_length=100)
    idea: str = Field(default="", max_length=3000)
    genre: str = "Aventura"
    duration: str = "1-3 minutos"
    style: str = "Animación 3D tipo bloques"
    format: str = "Vertical 9:16"


class AIAction(BaseModel):
    action: Literal["generate", "continue", "revise", "expand"]
    instructions: str = Field(default="", max_length=3000)


def _session_serializer() -> URLSafeTimedSerializer:
    secret = os.getenv("SESSION_SECRET", "").strip()
    if len(secret) < 32 or secret.startswith("CAMBIA_"):
        raise HTTPException(
            503,
            "Configura SESSION_SECRET con al menos 32 caracteres aleatorios en el servidor.",
        )
    return URLSafeTimedSerializer(secret)


def current_user(request: Request) -> str | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    try:
        data = _session_serializer().loads(token, max_age=60 * 60 * 24 * 7)
        username = data.get("username")
        return username if isinstance(username, str) else None
    except (BadSignature, SignatureExpired, HTTPException):
        return None


def require_auth(request: Request) -> str:
    user = current_user(request)
    if not user:
        raise HTTPException(401, "Inicia sesión para continuar.")
    return user


def require_expected_origin(request: Request) -> None:
    origin = request.headers.get("origin", "").rstrip("/")
    expected_origin = os.getenv("APP_ORIGIN", "").strip().rstrip("/")
    if expected_origin and origin and not secrets.compare_digest(origin, expected_origin):
        raise HTTPException(403, "Origen de solicitud no permitido.")


def require_csrf(request: Request) -> str:
    user = require_auth(request)
    require_expected_origin(request)
    token = request.headers.get("x-csrf-token", "")
    if not token or not secrets.compare_digest(token, CSRF_TOKENS.get(user, "")):
        raise HTTPException(403, "Token de seguridad inválido. Recarga la página.")
    return user


def _validate_project(project: Any) -> dict[str, Any]:
    if not isinstance(project, dict):
        raise HTTPException(422, "El proyecto debe ser un objeto JSON.")
    data = dict(project)
    title = data.get("title")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 100:
        raise HTTPException(422, "El título debe tener entre 1 y 100 caracteres.")
    for key, limit in (("idea", 3000), ("logline", 10000), ("story", 50000)):
        value = data.get(key, "")
        if not isinstance(value, str) or len(value) > limit:
            raise HTTPException(422, f"El campo {key} no es válido.")
    for key, limit in (("characters", 50), ("scenes", 100)):
        value = data.get(key, [])
        if not isinstance(value, list) or len(value) > limit:
            raise HTTPException(422, f"El campo {key} no es válido.")
        if any(not isinstance(item, dict) for item in value):
            raise HTTPException(422, f"Los elementos de {key} deben ser objetos.")
    rules = data.get("continuity_rules", [])
    if not isinstance(rules, list) or len(rules) > 100 or any(
        not isinstance(rule, str) or len(rule) > 2000 for rule in rules
    ):
        raise HTTPException(422, "Las reglas de continuidad no son válidas.")
    if not isinstance(data.get("production", {}), dict):
        raise HTTPException(422, "Los datos de producción no son válidos.")
    if len(json.dumps(data, ensure_ascii=False)) > 1_000_000:
        raise HTTPException(413, "El proyecto supera el tamaño máximo de 1 MB.")
    return data


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
    )
    return response


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/status")
def status() -> dict[str, Any]:
    ai_status = get_ai_status()
    return {
        "name": "NOX CODE",
        "version": app.version,
        "status": "online",
        "ai_mode": ai_status["mode"],
        "ai_configured": ai_status["configured"],
    }


@app.get("/api/me")
def me(request: Request) -> dict[str, Any]:
    user = current_user(request)
    if not user:
        return {"authenticated": False}
    csrf = CSRF_TOKENS.setdefault(user, secrets.token_urlsafe(32))
    return {"authenticated": True, "username": user, "csrf": csrf}


@app.post("/api/login")
def login(body: LoginBody, request: Request, response: Response) -> dict[str, bool]:
    require_expected_origin(request)
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    attempts = login_attempts[ip]
    while attempts and now - attempts[0] > 600:
        attempts.popleft()
    if len(attempts) >= 8:
        raise HTTPException(429, "Demasiados intentos. Espera 10 minutos.")
    expected_user = os.getenv("ADMIN_USERNAME", "").strip()
    expected_pass = os.getenv("ADMIN_PASSWORD", "")
    if (
        not expected_user
        or not expected_pass
        or expected_pass.startswith("CAMBIA_")
    ):
        raise HTTPException(503, "Configura ADMIN_USERNAME y ADMIN_PASSWORD en el servidor.")
    serializer = _session_serializer()
    if not (
        secrets.compare_digest(body.username, expected_user)
        and secrets.compare_digest(body.password, expected_pass)
    ):
        attempts.append(now)
        raise HTTPException(401, "Usuario o contraseña incorrectos.")
    token = serializer.dumps({"username": expected_user})
    CSRF_TOKENS[expected_user] = secrets.token_urlsafe(32)
    secure_cookie = request.url.scheme == "https" or os.getenv(
        "COOKIE_SECURE", ""
    ).lower() in {"1", "true", "yes"}
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=604800,
        path="/",
    )
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response) -> dict[str, bool]:
    user = require_csrf(request)
    CSRF_TOKENS.pop(user, None)
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    return {"ok": True}


@app.post("/api/story")
async def create_story(request: Request) -> dict[str, Any]:
    require_csrf(request)
    try:
        data = validate_story_input(await request.json())
        result = await generate_story(data)
    except AIConfigurationError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(502, str(exc)) from exc
    result["input"] = data
    result["idea"] = data["idea"]
    project_id = db.create_project(_validate_project(result))
    result["id"] = project_id
    return result


@app.get("/api/projects")
def projects(request: Request) -> list[dict[str, Any]]:
    require_auth(request)
    return db.list_projects()


@app.post("/api/projects", status_code=201)
def create_project(body: ProjectCreate, request: Request) -> dict[str, Any]:
    require_csrf(request)
    data = body.model_dump()
    if not data["title"].strip():
        raise HTTPException(422, "El título no puede estar vacío.")
    try:
        story_input = validate_story_input(
            {**data, "idea": data["idea"] or "Borrador de proyecto sin idea todavía."}
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not data["idea"]:
        story_input["idea"] = ""
    project = {
        **story_input,
        "title": data["title"].strip(),
        "logline": "",
        "story": "",
        "characters": [],
        "scenes": [],
        "continuity_rules": [],
        "production": {
            "style": data["style"],
            "format": data["format"],
            "duration": data["duration"],
        },
        "is_demo": False,
        "ai_mode": "not_generated",
    }
    project_id = db.create_project(project)
    return db.get_project(project_id) or {}


@app.get("/api/projects/{project_id}")
def project(project_id: int, request: Request) -> dict[str, Any]:
    require_auth(request)
    result = db.get_project(project_id)
    if result is None:
        raise HTTPException(404, "Proyecto no encontrado.")
    return result


@app.put("/api/projects/{project_id}")
async def update_project(project_id: int, request: Request) -> dict[str, Any]:
    require_csrf(request)
    project_data = _validate_project(await request.json())
    if not db.update_project(project_id, project_data):
        raise HTTPException(404, "Proyecto no encontrado.")
    return db.get_project(project_id) or {}


@app.get("/api/projects/{project_id}/versions")
def project_versions(project_id: int, request: Request) -> list[dict[str, Any]]:
    require_auth(request)
    if db.get_project(project_id) is None:
        raise HTTPException(404, "Proyecto no encontrado.")
    return db.list_project_versions(project_id)


@app.get("/api/projects/{project_id}/versions/{version}")
def project_version(project_id: int, version: int, request: Request) -> dict[str, Any]:
    require_auth(request)
    result = db.get_project_version(project_id, version)
    if result is None:
        raise HTTPException(404, "Versión no encontrada.")
    return result


@app.post("/api/projects/{project_id}/versions/{version}/restore")
def restore_project_version(
    project_id: int, version: int, request: Request
) -> dict[str, Any]:
    require_csrf(request)
    snapshot = db.get_project_version(project_id, version)
    if snapshot is None:
        raise HTTPException(404, "Versión no encontrada.")
    if not db.update_project(project_id, snapshot):
        raise HTTPException(404, "Proyecto no encontrado.")
    return db.get_project(project_id) or {}


@app.post("/api/projects/{project_id}/ai")
async def project_ai_action(
    project_id: int, body: AIAction, request: Request
) -> dict[str, Any]:
    require_csrf(request)
    existing = db.get_project(project_id)
    if existing is None:
        raise HTTPException(404, "Proyecto no encontrado.")
    input_data = existing.get("input") or existing
    try:
        data = validate_story_input(input_data)
        result = await generate_story(
            data,
            operation=body.action,
            current_project=existing if body.action != "generate" else None,
            instructions=body.instructions.strip(),
        )
    except AIConfigurationError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(502, str(exc)) from exc
    result["input"] = data
    result["idea"] = data["idea"]
    result["ai_operation"] = body.action
    if not db.update_project(project_id, _validate_project(result)):
        raise HTTPException(404, "Proyecto no encontrado.")
    return db.get_project(project_id) or {}


@app.get("/api/projects/{project_id}/export")
def export_project(
    project_id: int, request: Request, format: Literal["json", "markdown"] = "json"
) -> Response:
    require_auth(request)
    project_data = db.get_project(project_id)
    if project_data is None:
        raise HTTPException(404, "Proyecto no encontrado.")
    if format == "json":
        content = json.dumps(project_data, ensure_ascii=False, indent=2)
        return Response(
            content,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="nox-project-{project_id}.json"'},
        )
    scenes = project_data.get("scenes", [])
    body = [
        f"# {project_data.get('title', 'NOX CODE')}",
        "",
        str(project_data.get("logline", "")),
        "",
        str(project_data.get("story", "")),
        "",
        "## Personajes",
    ]
    for character in project_data.get("characters", []):
        body.extend(
            [
                f"### {character.get('name', 'Personaje')}",
                str(character.get("visual_description", "")),
                str(character.get("personality", "")),
                "",
            ]
        )
    body.append("## Escenas")
    for scene in scenes:
        body.extend(
            [
                f"### Escena {scene.get('number', '')}: {scene.get('title', '')}",
                str(scene.get("action", "")),
                str(scene.get("dialogue", "")),
                "",
            ]
        )
    body.extend(["## Continuidad"])
    body.extend(f"- {rule}" for rule in project_data.get("continuity_rules", []))
    body.extend(["", "## Producción"])
    body.extend(f"- **{key}:** {value}" for key, value in project_data.get("production", {}).items())
    return PlainTextResponse(
        "\n".join(body),
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="nox-project-{project_id}.md"'},
    )


@app.get("/api/media/capabilities")
def media_status(request: Request) -> list[dict[str, Any]]:
    require_auth(request)
    return media_capabilities()


@app.post("/api/subtitles")
async def subtitles(request: Request) -> PlainTextResponse:
    require_csrf(request)
    body = await request.json()
    scenes = body.get("scenes") if isinstance(body, dict) else None
    if not isinstance(scenes, list) or not scenes or len(scenes) > 100:
        raise HTTPException(422, "Escenas inválidas.")
    duration = body.get("seconds", 60)
    if type(duration) is not int or not 1 <= duration <= 86_400:
        raise HTTPException(422, "Duración inválida.")
    try:
        subtitles_text = make_srt(scenes, duration)
    except (AttributeError, TypeError, ValueError) as exc:
        raise HTTPException(422, "No se pudieron generar subtítulos para estas escenas.") from exc
    return PlainTextResponse(subtitles_text, media_type="text/plain; charset=utf-8")
