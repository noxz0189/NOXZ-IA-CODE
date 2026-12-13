# NOX CODE v0.3 — Creative Studio privado

NOX CODE mantiene dos aplicaciones independientes en el repositorio: Node.js en la raíz y Python/FastAPI en esta carpeta. Esta guía describe la aplicación FastAPI. Incluye inicio de sesión de administrador, proyectos y versiones SQLite, un estudio de escritura con modo demo local y proveedor de IA compatible con OpenAI configurable.

## Funciones disponibles
- Crear proyectos, editar la historia, logline, personajes, escenas/storyboard y reglas de continuidad.
- Guardar proyectos SQLite, ver revisiones y restaurar una versión anterior.
- Exportar proyectos en JSON y Markdown y crear archivos SRT aproximados desde escenas.
- Generar una historia con un proveedor compatible con `POST /v1/chat/completions`, o usar la plantilla local de demostración.
- Solicitar a la IA continuar, revisar o ampliar un proyecto existente manteniendo el contexto enviado.
- Sesión firmada en cookie `HttpOnly`, `SameSite=Lax`, CSRF para mutaciones, validación opcional del origen, límite de intentos de login y cabeceras de seguridad.
- Adaptadores de medios desacoplados definidos en `app/media/`; el endpoint de capacidades informa qué está realmente disponible.

## Pendiente; no se simula
- No genera imágenes, voces, música, efectos, animación ni archivos de video/MP4. Los adaptadores son solo una interfaz de extensión; aún no hay proveedores de medios conectados.
- Los subtítulos son aproximados por duración de escena, no sincronización automática a partir de voz.
- Un modelo no garantiza continuidad perfecta: revisa los resultados y conserva las versiones.
- El modo demo es una plantilla determinista sin razonamiento generativo.

## Instalar y ejecutar
Requiere Python 3.11 o posterior:
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edita .env: configura ADMIN_PASSWORD y SESSION_SECRET antes de iniciar sesión.
# Genera un secreto local aleatorio de 48 bytes:
python -c "import secrets; print(secrets.token_urlsafe(48))"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Abre <http://127.0.0.1:8000>. Reinicia el servidor después de cambiar `.env`.

## Configurar la IA

El comportamiento predeterminado (`AI_MODE=demo`) no hace llamadas de red. Para
usar un modelo compatible con OpenAI, configura en el servidor:

```dotenv
AI_MODE=openai
AI_API_KEY=tu-clave-privada
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=identificador-del-modelo
```

`AI_MODE=auto` elige IA real cuando están definidas la clave y el modelo; si no
hay ninguna de las dos, usa demo. Una configuración parcial o inválida produce
un error visible y no cambia silenciosamente a demo. La clave nunca se envía al
navegador. No introduzcas secretos en prompts, URLs o archivos versionados.

También se puede apuntar a un servidor local que implemente la API compatible
con OpenAI. Por ejemplo, configura la URL local documentada por ese servidor y
un modelo ya instalado; no requiere contratar un servicio, aunque los modelos
locales necesitan espacio, memoria y capacidad de cómputo. Las llamadas a
proveedores externos pueden tener costo y envían el texto del proyecto a ese
proveedor; esta aplicación no contrata, activa ni llama servicios por sí sola.

## Privacidad y configuración segura

- Cambia `ADMIN_USERNAME`, `ADMIN_PASSWORD` y `SESSION_SECRET` (al menos 32 caracteres aleatorios). La aplicación rechaza el secreto predeterminado o de ejemplo al iniciar sesión.
- En una publicación HTTPS, configura `COOKIE_SECURE=true` y `APP_ORIGIN` como el origen público exacto, por ejemplo `https://tu-app.example`.
- Mantén `.env` fuera de Git. SQLite almacena historias y versiones localmente; protege el disco y crea backups cifrados fuera de esta aplicación.
- El rate limit y los tokens CSRF están en memoria: una sola instancia de servidor; no hay soporte multiusuario ni sesiones distribuidas.
- Protege el servidor y las copias de seguridad. Esto es una base para uso privado, no una auditoría profesional.

## Pruebas
Desde esta carpeta instala las dependencias de desarrollo y ejecuta:
```bash
pip install -r requirements-dev.txt
pytest
```

## Mapa de código
- `app/main.py`: API, autenticación, permisos, proyectos, versiones y exportación.
- `app/ai.py`: configuración del proveedor, validación de respuesta y demo.
- `app/db.py`: almacenamiento SQLite y migración de versiones.
- `app/media/`: contrato y registro de capacidades de medios.
- `app/static/`: panel del estudio.
- `tests/`: pruebas unitarias, API, persistencia y seguridad básica.
- `docs/ROADMAP.md`: funciones disponibles y trabajo multimedia pendiente.
