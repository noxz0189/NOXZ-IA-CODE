# NOX CODE v0.2.0 — Starter privado con backend

Esta versión amplía el prototipo inicial: ya incluye una API backend, inicio de sesión de administrador, almacenamiento SQLite, generación de guion con proveedor de IA configurable, modo de demostración sin API, exportación JSON y subtítulos SRT.

## Lo que sí incluye
- Backend Python/FastAPI.
- Panel web adaptable a celular.
- Acceso privado de un administrador mediante contraseña configurada en variables de entorno.
- Cookie de sesión firmada, `HttpOnly`, `SameSite=Lax` y protección CSRF sencilla para acciones de escritura.
- Límite básico de intentos de inicio de sesión en memoria.
- Base de datos SQLite para proyectos.
- Generador de guion: usa un proveedor compatible con la API de OpenAI si configuras `AI_API_KEY`; sin clave, usa un generador de demostración basado en plantillas.
- Generación de subtítulos SRT aproximados a partir del texto de escenas.
- Exportación de proyecto JSON y copia de prompt de producción.
- Pruebas básicas de lógica.

## Lo que todavía NO incluye
- No genera por sí solo archivos de video 3D, modelos 3D, música ni voz. La aplicación prepara guion, escenas, prompts y SRT. Para renderizar video se necesita conectar un proveedor de video/audio o un motor 3D y asumir sus límites y costos.
- No hay tokens infinitos. El consumo depende del proveedor y de sus cuotas.
- El modo demo no es un modelo de IA ni tiene razonamiento generativo real.
- La protección es un punto de partida, no una auditoría profesional ni una garantía de seguridad.

## Ejecutarlo localmente
Requiere Python 3.11+ en una computadora o entorno de servidor:
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edita .env y configura ADMIN_PASSWORD y SESSION_SECRET
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Abre `http://127.0.0.1:8000`.

## Ejecutar las pruebas
Desde esta carpeta, instala las dependencias de desarrollo y ejecuta pytest:
```bash
pip install -r requirements-dev.txt
pytest
```

## Publicarlo desde iPhone
Puedes usar un entorno cloud que permita desplegar una aplicación Python desde GitHub. Desde Safari:
1. Sube el contenido de esta carpeta a un repositorio privado de GitHub.
2. En tu plataforma de hosting, importa ese repositorio.
3. Selecciona Python / FastAPI y el comando de inicio:
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Configura las variables secretas del servicio (NO las pongas en GitHub):
   - `ADMIN_USERNAME`: nombre de administrador.
   - `ADMIN_PASSWORD`: contraseña larga y única.
   - `SESSION_SECRET`: cadena aleatoria de al menos 32 caracteres.
   - `AI_API_KEY`: opcional, clave de tu proveedor de IA.
   - `AI_BASE_URL`: opcional, URL base compatible con OpenAI.
   - `AI_MODEL`: opcional, identificador del modelo.
   - `APP_ORIGIN`: URL pública exacta de tu aplicación, por ejemplo `https://tu-app.example`.
5. Despliega y abre la URL HTTPS en Safari.

La disponibilidad de planes gratuitos cambia. Comprueba límites, suspensión por inactividad y necesidad de tarjeta antes de elegir hosting. Un repositorio privado no hace privado automáticamente el sitio desplegado: la autenticación del backend es necesaria.

## Variables de entorno
Consulta `.env.example`. En producción usa HTTPS. Cambia `SESSION_SECRET` y `ADMIN_PASSWORD`; no compartas `.env`, claves ni capturas que las muestren.

## Estructura
- `app/main.py`: endpoints, login, sesiones, CSRF.
- `app/ai.py`: proveedor de IA y modo demo.
- `app/story.py`: validación y construcción de storyboard / SRT.
- `app/db.py`: SQLite.
- `app/static/`: interfaz.
- `tests/`: pruebas.
- `docs/ROADMAP.md`: siguiente etapa de video, voz y 3D.
