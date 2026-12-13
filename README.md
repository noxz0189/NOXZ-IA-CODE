# NOX CODE

Este repositorio conserva dos aplicaciones independientes: la aplicación Node.js
original en la raíz y el proyecto Python/FastAPI v0.2.0 completo en
[`NOX-CODE-v0.2.0/`](NOX-CODE-v0.2.0/). Cada una se instala, ejecuta y prueba
por separado; no comparten servidor ni base de datos. El archivo
[`NOX-CODE-v0.2.0-completo.zip`](NOX-CODE-v0.2.0-completo.zip) se conserva como
archivo original.

## Aplicación Node.js (raíz)

Requiere Node.js 22 o posterior.

```bash
npm install
npm start
```

Abre <http://localhost:3000> y crea la contraseña del administrador desde la
pantalla inicial. Para configurar la ubicación de la base de datos o el puerto:

```bash
cp .env.example .env
NOX_PORT=3000 NOX_DB_PATH=./data/nox.db npm start
```

La aplicación ofrece gestión de proyectos, generación local de historias y
escenas, edición de guion y storyboard, y exportación JSON, Markdown e impresión
/PDF. No requiere claves de API ni servicios de pago.

Pruebas de Node.js, desde la raíz:

```bash
npm test
```

## Aplicación Python/FastAPI

Requiere Python 3.11 o posterior. Ejecuta los comandos desde
`NOX-CODE-v0.2.0/`:

```bash
cd NOX-CODE-v0.2.0
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
```

Configura en `.env` `ADMIN_USERNAME`, `ADMIN_PASSWORD` y un `SESSION_SECRET`
aleatorio de al menos 32 caracteres. No publiques ese archivo ni secretos.
Inicia el servidor:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Abre <http://127.0.0.1:8000>. Sin `AI_API_KEY` y `AI_MODEL`, la generación usa
el modo de demostración. La aplicación FastAPI incluye autenticación de
administrador, almacenamiento SQLite, generación de guiones, subtítulos SRT y
exportación de proyectos. No renderiza video, audio ni modelos 3D por sí sola.
Consulta [`NOX-CODE-v0.2.0/README.md`](NOX-CODE-v0.2.0/README.md) para más detalles
de configuración, despliegue y límites funcionales.

Para activar una IA compatible con OpenAI, cambia `AI_MODE=demo` a
`AI_MODE=openai` y configura `AI_API_KEY`, `AI_BASE_URL` y `AI_MODEL` en el
`.env` del servidor. Las llamadas pueden tener costo si se usa un proveedor
externo; para evitar gastos, mantén modo demo o conecta un servidor local
compatible. Las claves nunca se muestran en el navegador.

El estudio FastAPI permite editar y versionar historias, personajes, escenas y
continuidad. La interfaz de medios indica qué está disponible; imágenes,
voz, música, animación y generación de MP4 todavía no están implementados.

Pruebas de FastAPI, desde `NOX-CODE-v0.2.0/`:

```bash
pip install -r requirements-dev.txt
pytest
```
