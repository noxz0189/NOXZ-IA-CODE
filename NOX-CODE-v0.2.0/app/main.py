from __future__ import annotations
import os, secrets, time
from collections import defaultdict, deque
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from pydantic import BaseModel
from . import db
from .ai import generate_story
from .story import validate_story_input, make_srt

load_dotenv()
app = FastAPI(title="NOX CODE API", version="0.2.0")
BASE = Path(__file__).parent
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
SESSION_COOKIE = "nox_session"
serializer = URLSafeTimedSerializer(os.getenv("SESSION_SECRET", "unsafe-development-secret-change-me"))
login_attempts = defaultdict(deque)
CSRF_TOKENS = {}

class LoginBody(BaseModel):
    username: str
    password: str

def current_user(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if not token: return None
    try:
        data = serializer.loads(token, max_age=60 * 60 * 24 * 7)
        return data.get("username")
    except (BadSignature, SignatureExpired):
        return None

def require_auth(request: Request):
    user = current_user(request)
    if not user: raise HTTPException(401, "Inicia sesión para continuar.")
    return user

def require_csrf(request: Request):
    user = require_auth(request)
    token = request.headers.get("x-csrf-token", "")
    if not token or not secrets.compare_digest(token, CSRF_TOKENS.get(user, "")):
        raise HTTPException(403, "Token de seguridad inválido. Recarga la página.")
    return user

@app.on_event("startup")
def startup():
    db.init_db()

@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/api/status")
def status():
    return {"name":"NOX CODE","version":"0.2.0","status":"online","ai_configured":bool(os.getenv("AI_API_KEY") and os.getenv("AI_MODEL"))}

@app.get("/api/me")
def me(request: Request):
    user = current_user(request)
    if not user: return {"authenticated":False}
    csrf = CSRF_TOKENS.setdefault(user, secrets.token_urlsafe(32))
    return {"authenticated":True,"username":user,"csrf":csrf}

@app.post("/api/login")
def login(body: LoginBody, request: Request, response: Response):
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    q = login_attempts[ip]
    while q and now - q[0] > 600: q.popleft()
    if len(q) >= 8: raise HTTPException(429, "Demasiados intentos. Espera 10 minutos.")
    expected_user = os.getenv("ADMIN_USERNAME", "")
    expected_pass = os.getenv("ADMIN_PASSWORD", "")
    if not expected_user or not expected_pass or expected_pass.startswith("CAMBIA_"):
        raise HTTPException(503, "Configura ADMIN_USERNAME y ADMIN_PASSWORD en el servidor.")
    if not (secrets.compare_digest(body.username, expected_user) and secrets.compare_digest(body.password, expected_pass)):
        q.append(now)
        raise HTTPException(401, "Usuario o contraseña incorrectos.")
    token = serializer.dumps({"username":expected_user})
    CSRF_TOKENS[expected_user] = secrets.token_urlsafe(32)
    response.set_cookie(SESSION_COOKIE, token, httponly=True, secure=request.url.scheme=="https",
                        samesite="lax", max_age=604800, path="/")
    return {"ok":True}

@app.post("/api/logout")
def logout(request: Request, response: Response):
    user = require_csrf(request)
    CSRF_TOKENS.pop(user, None)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"ok":True}

@app.post("/api/story")
async def create_story(request: Request):
    require_csrf(request)
    try:
        raw = await request.json()
        data = validate_story_input(raw)
        result = await generate_story(data)
        result["input"] = data
        project_id = db.save_project(result)
        result["id"] = project_id
        return result
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except Exception:
        raise HTTPException(502, "No se pudo generar el guion. Revisa el proveedor de IA y sus límites.")

@app.get("/api/projects")
def projects(request: Request):
    require_auth(request)
    return db.list_projects()

@app.get("/api/projects/{project_id}")
def project(project_id: int, request: Request):
    require_auth(request)
    result = db.get_project(project_id)
    if result is None: raise HTTPException(404, "Proyecto no encontrado.")
    return result

@app.post("/api/subtitles")
async def subtitles(request: Request):
    require_csrf(request)
    body = await request.json()
    scenes = body.get("scenes")
    if not isinstance(scenes, list) or len(scenes) > 30:
        raise HTTPException(422, "Escenas inválidas.")
    duration = body.get("seconds", 60)
    if type(duration) is not int or not 1 <= duration <= 7200:
        raise HTTPException(422, "Duración inválida.")
    return PlainTextResponse(make_srt(scenes, duration), media_type="text/plain; charset=utf-8")
