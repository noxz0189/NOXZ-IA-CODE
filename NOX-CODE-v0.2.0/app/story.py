from __future__ import annotations
import re
from typing import Any

GENRES = {"Aventura", "Drama", "Comedia", "Misterio", "Suspenso", "Inspiradora", "Fantasía"}
DURATIONS = {"30-60 segundos", "1-3 minutos", "5-10 minutos", "10-20 minutos", "episodio largo"}
STYLES = {"Animación 3D tipo bloques", "Animación 3D cinematográfica", "Cartoon 3D familiar", "Realismo estilizado"}
FORMATS = {"Vertical 9:16", "Horizontal 16:9", "Cuadrado 1:1"}

def validate_story_input(data: dict[str, Any]) -> dict[str, str]:
    if not isinstance(data, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON.")
    idea = data.get("idea")
    if not isinstance(idea, str):
        raise ValueError("La idea debe ser texto.")
    idea = idea.strip()
    if not 12 <= len(idea) <= 3000:
        raise ValueError("La idea debe tener entre 12 y 3000 caracteres.")
    genre = data.get("genre", "Aventura")
    duration = data.get("duration", "1-3 minutos")
    style = data.get("style", "Animación 3D tipo bloques")
    format_ = data.get("format", "Vertical 9:16")
    if genre not in GENRES: raise ValueError("Género no permitido.")
    if duration not in DURATIONS: raise ValueError("Duración no permitida.")
    if style not in STYLES: raise ValueError("Estilo visual no permitido.")
    if format_ not in FORMATS: raise ValueError("Formato no permitido.")
    return {"idea": idea, "genre": genre, "duration": duration, "style": style, "format": format_}

def demo_story(data: dict[str, str]) -> dict[str, Any]:
    beats = [
        ("Presentación", "Presenta al protagonista, su mundo y su objetivo.", "Plano general del lugar; acercamiento al protagonista."),
        ("Incidente", "Un acontecimiento altera la rutina y plantea el conflicto.", "Plano medio del incidente y primer plano de la reacción."),
        ("Obstáculo", "Una dificultad complica el objetivo y eleva la tensión.", "Planos alternos de acción y reacción."),
        ("Decisión", "El protagonista toma una decisión que revela su carácter.", "Primer plano, pausa dramática y movimiento de cámara suave."),
        ("Clímax y desenlace", "La decisión conduce a una consecuencia y cierra el conflicto.", "Plano amplio del resultado y una imagen final memorable."),
    ]
    scenes = []
    for i, (title, action, camera) in enumerate(beats, 1):
        scenes.append({
            "number": i, "title": title, "action": action,
            "camera": camera,
            "dialogue": "Narrador: " + data["idea"] if i == 1 else "",
            "subtitle": data["idea"] if i == 1 else action,
            "audio": "Ambiente del escenario; música instrumental original y discreta, sin tapar las voces."
        })
    return {
        "title": data["idea"].split(".")[0][:70],
        "logline": f"Una historia de {data['genre'].lower()} sobre: {data['idea']}",
        "characters": [{"name": "Protagonista", "visual_description": "Definir rasgos, vestuario y colores; mantenerlos idénticos en todas las escenas.", "personality": "Definir objetivo, motivación y defecto."}],
        "scenes": scenes,
        "continuity_rules": ["Mantener el mismo diseño, vestuario y proporciones de cada personaje.", "Respetar la geografía del escenario y la dirección de movimiento.", "Cada escena debe causar o preparar la siguiente.", "No introducir objetos o personajes sin presentarlos."],
        "production": {"style": data["style"], "format": data["format"], "duration": data["duration"], "music": "Música original o con licencia adecuada.", "note": "Estructura de demostración: revisar y desarrollar antes de producir."},
        "is_demo": True
    }

def make_srt(scenes: list[dict[str, Any]], total_seconds: int = 60) -> str:
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("No hay escenas para subtitular.")
    lines = []
    count = len(scenes)
    slot = max(3, total_seconds // count)
    for i, scene in enumerate(scenes, 1):
        start = (i - 1) * slot
        end = min(total_seconds, start + slot)
        text = str(scene.get("subtitle") or scene.get("dialogue") or scene.get("action") or "").strip()
        if not text:
            continue
        text = re.sub(r"\s+", " ", text)
        lines.extend([str(i), f"{_timestamp(start)} --> {_timestamp(end)}", text, ""])
    return "\n".join(lines)

def _timestamp(seconds: int) -> str:
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02}:{m:02}:{s:02},000"
