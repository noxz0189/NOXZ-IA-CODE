from __future__ import annotations
import json
import os
import httpx
from .story import demo_story

async def generate_story(data: dict) -> dict:
    api_key = os.getenv("AI_API_KEY", "").strip()
    base_url = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("AI_MODEL", "").strip()
    if not api_key or not model:
        return demo_story(data)

    system = """Eres NOX CODE, guionista y director de animación. Responde SOLO JSON válido, sin markdown.
Crea una historia coherente con causalidad clara, personajes consistentes y un arco completo.
Devuelve este esquema: {"title":str,"logline":str,"characters":[{"name":str,"visual_description":str,"personality":str}],"scenes":[{"number":int,"title":str,"action":str,"camera":str,"dialogue":str,"subtitle":str,"audio":str}],"continuity_rules":[str],"production":{"style":str,"format":str,"duration":str,"music":str}}.
Crea entre 5 y 12 escenas según duración. No afirmes que el video ya está renderizado."""
    user = "Parámetros del usuario:\n" + json.dumps(data, ensure_ascii=False)
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "temperature": 0.75, "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        )
        response.raise_for_status()
        payload = response.json()
    text = payload["choices"][0]["message"]["content"]
    result = json.loads(text)
    if not isinstance(result.get("scenes"), list) or not result["scenes"]:
        raise ValueError("El modelo devolvió un guion sin escenas.")
    result["is_demo"] = False
    return result
