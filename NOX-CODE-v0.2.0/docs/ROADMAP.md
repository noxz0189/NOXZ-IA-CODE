# NOX CODE — siguientes etapas

## v0.3 — Cerebro y memoria
- Mejorar memoria de proyecto y biblia de personajes.
- Recuperar proyectos y editar escenas.
- Validación de salida del modelo y reintentos.
- Presupuestos por solicitud y límites de uso.

## v0.4 — Preproducción visual
- Generación de prompts por plano.
- Fichas visuales de personajes y escenarios.
- Referencias de vestuario, paleta, iluminación y cámara.
- Exportar paquetes de prompts por escena.

## v0.5 — Audio
- Integrar proveedor TTS para voces.
- Generar o seleccionar música con licencia.
- Sincronizar subtítulos a partir de marcas de tiempo reales.
- Mezclar audio respetando niveles y derechos.

## v0.6 — Video y 3D
- Adaptadores para proveedores de generación de video.
- Cola de trabajos asíncronos y consulta de estado.
- Render por clips y ensamblado.
- Alternativa Blender/3D si se dispone de un entorno compatible.
- Exportación MP4 y control de relación de aspecto.

## Seguridad antes de abrir a otras personas
- Sustituir el login simple por proveedor de identidad robusto o hash de contraseña con Argon2.
- Persistir sesiones/CSRF en almacenamiento compartido si hay varias instancias.
- Añadir protección CSRF formal, rate limiting distribuido, HTTPS obligatorio y cabeceras de seguridad.
- Backups cifrados, política de retención y gestión de secretos.
- Añadir autorización por rol si se incorporan cuentas VIP.
- Revisión de dependencias y pruebas de penetración autorizadas.
