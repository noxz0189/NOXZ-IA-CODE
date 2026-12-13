# NOX CODE v0.2.0

La versión principal de este repositorio es la aplicación Python/FastAPI. El
código completo está en [`NOX-CODE-v0.2.0/`](NOX-CODE-v0.2.0/); el archivo ZIP
original también se conserva en la raíz. Esta rama no combina la aplicación
Node.js anterior.

## Requisitos

- Python 3.11 o posterior.

## Instalación y ejecución

```bash
cd NOX-CODE-v0.2.0
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` y define `ADMIN_USERNAME`, `ADMIN_PASSWORD` y un `SESSION_SECRET`
aleatorio de al menos 32 caracteres. No publiques ese archivo ni secretos.
Después inicia la aplicación:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Abre <http://127.0.0.1:8000>. Sin `AI_API_KEY` y `AI_MODEL`, la generación usa
el modo de demostración. Consulta [`NOX-CODE-v0.2.0/README.md`](NOX-CODE-v0.2.0/README.md)
para configuración, despliegue y límites funcionales.

## Pruebas

Desde `NOX-CODE-v0.2.0/`, con el entorno virtual activado:

```bash
pip install -r requirements-dev.txt
pytest
```
