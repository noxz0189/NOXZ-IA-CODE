# NOX CODE — estado y siguientes etapas

## Disponible en esta fase
- Proveedor de texto compatible con OpenAI por `AI_API_KEY`, `AI_BASE_URL` y `AI_MODEL`, sin claves en el cliente.
- Modo demo local claramente marcado; no hace llamadas de red ni pretende ser IA.
- Generar, continuar, revisar y ampliar historias con el contexto del proyecto.
- Proyectos SQLite, edición de historia/personajes/escenas, snapshots y restauración de versiones.
- Exportación JSON/Markdown y subtítulos SRT aproximados.
- Contrato `MediaAdapter` y listado explícito de capacidades disponibles y pendientes.
- Login administrativo, cookie firmada, CSRF, control opcional `APP_ORIGIN` y cabeceras básicas.

## Pendiente: producción multimedia real

No hay un proveedor de generación de imágenes, voz, música, efectos, animación ni video conectado. `app/media/base.py` define el límite que debe implementar cada adaptador y `app/media/registry.py` comunica el estado; no se crean recursos falsos ni archivos MP4 de muestra. Para completar cada integración se necesita seleccionar un modelo/proveedor, revisar licencia, hardware, formatos, almacenamiento, límites y costos.

Subtítulos SRT se calculan aproximadamente por escena y duración indicada; aún no se sincronizan con audio. Videos de duración arbitraria requieren una cola de trabajos, procesamiento por segmentos, almacenamiento y ensamblado/validación antes de ofrecer exportación MP4.

## Seguridad y operación pendientes
- Login es para un solo administrador; rate limiting y CSRF viven en memoria y no se comparten entre instancias.
- No existe recuperación de contraseña, gestión de usuarios/roles, backup automatizado ni cifrado de base de datos.
- Antes de publicar en Internet: HTTPS obligatorio, `COOKIE_SECURE=true`, secreto aleatorio, política de backups, límites de consumo del proveedor y revisión de seguridad independiente.
- Los prompts y el texto enviados a una IA externa abandonan este servidor; usa un proveedor local si el contenido no debe salir de tu equipo.
