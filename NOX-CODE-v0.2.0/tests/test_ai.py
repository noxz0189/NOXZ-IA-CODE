import asyncio
import json

import pytest

from app import ai
from app.story import validate_story_input


def test_demo_mode_is_explicit_and_does_not_call_provider(monkeypatch):
    monkeypatch.setenv("AI_MODE", "demo")
    monkeypatch.setenv("AI_API_KEY", "never-return-this")
    monkeypatch.setenv("AI_MODEL", "example-model")

    class NoNetworkClient:
        def __init__(self, **kwargs):
            raise AssertionError("demo mode must not make network requests")

    monkeypatch.setattr(ai.httpx, "AsyncClient", NoNetworkClient)

    result = asyncio.run(
        ai.generate_story(validate_story_input({"idea": "Una historia de prueba larga.", "genre": "Aventura"}))
    )

    assert result["is_demo"] is True
    assert result["ai_mode"] == "demo"
    assert len(result["scenes"]) == 5
    assert "never-return-this" not in json.dumps(result)


def test_partial_real_configuration_does_not_fall_back_to_demo(monkeypatch):
    monkeypatch.setenv("AI_MODE", "auto")
    monkeypatch.setenv("AI_API_KEY", "configured-key")
    monkeypatch.delenv("AI_MODEL", raising=False)

    with pytest.raises(ai.AIConfigurationError, match="AI_API_KEY y AI_MODEL"):
        asyncio.run(ai.generate_story({"idea": "Una historia de prueba larga."}))

    assert ai.get_ai_status()["mode"] == "invalid"


def test_openai_compatible_provider_sends_key_only_server_side(monkeypatch):
    monkeypatch.setenv("AI_MODE", "openai")
    monkeypatch.setenv("AI_API_KEY", "private-test-key")
    monkeypatch.setenv("AI_BASE_URL", "https://provider.example/v1/")
    monkeypatch.setenv("AI_MODEL", "test-model")
    calls = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "choices": [{
                    "message": {
                        "content": json.dumps({
                            "title": "Una historia",
                            "logline": "Una aventura.",
                            "story": "La historia completa.",
                            "characters": [{"name": "Luz", "visual_description": "Abrigo azul", "personality": "Curiosa"}],
                            "scenes": [{"number": 1, "title": "Inicio", "action": "Luz descubre una pista."}],
                            "continuity_rules": ["Luz conserva su abrigo azul."],
                            "production": {"duration": "1-3 minutos"},
                        })
                    }
                }]
            }

    class FakeClient:
        def __init__(self, **kwargs):
            calls["timeout"] = kwargs["timeout"]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers, json):
            calls.update(url=url, headers=headers, payload=json)
            return FakeResponse()

    monkeypatch.setattr(ai.httpx, "AsyncClient", FakeClient)
    result = asyncio.run(ai.generate_story({"idea": "Una idea narrativa suficientemente larga."}))

    assert calls["url"] == "https://provider.example/v1/chat/completions"
    assert calls["headers"]["Authorization"] == "Bearer private-test-key"
    assert calls["payload"]["model"] == "test-model"
    assert result["ai_mode"] == "openai"
    assert result["characters"][0]["name"] == "Luz"
    assert "private-test-key" not in json.dumps(result)


def test_provider_output_must_include_valid_scenes(monkeypatch):
    monkeypatch.setenv("AI_MODE", "openai")
    monkeypatch.setenv("AI_API_KEY", "private-test-key")
    monkeypatch.setenv("AI_MODEL", "test-model")

    with pytest.raises(ai.AIProviderError, match="cantidad"):
        ai._validate_result({"title": "Historia", "scenes": []}, None)


def test_continuation_includes_and_preserves_project_continuity(monkeypatch):
    monkeypatch.setenv("AI_MODE", "openai")
    monkeypatch.setenv("AI_API_KEY", "private-test-key")
    monkeypatch.setenv("AI_MODEL", "test-model")
    calls = {}
    previous = {
        "title": "La llave",
        "logline": "Ada busca una llave.",
        "story": "Ada llega al faro.",
        "characters": [{"name": "Ada", "visual_description": "Abrigo azul", "personality": "Curiosa"}],
        "scenes": [{"number": 1, "title": "Faro", "action": "Ada llega."}],
        "continuity_rules": ["Ada siempre lleva el abrigo azul."],
        "production": {"format": "Horizontal 16:9"},
    }

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": {"content": json.dumps({
                "title": "La llave",
                "logline": "Ada busca una llave.",
                "story": "Ada entra al faro y encuentra una pista.",
                "scenes": [{"number": 2, "title": "La pista", "action": "Ada encuentra una nota."}],
            })}}]}

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers, json):
            calls["request"] = json
            return FakeResponse()

    monkeypatch.setattr(ai.httpx, "AsyncClient", FakeClient)
    result = asyncio.run(ai.generate_story(
        validate_story_input({"idea": "Ada busca una llave en el faro."}),
        operation="continue",
        current_project=previous,
        instructions="Continúa sin cambiar la ropa de Ada.",
    ))
    prompt = json.loads(calls["request"]["messages"][1]["content"])

    assert prompt["operation"] == "continue"
    assert prompt["user_instructions"] == "Continúa sin cambiar la ropa de Ada."
    assert prompt["existing_project"] == previous
    assert result["characters"] == previous["characters"]
    assert result["continuity_rules"] == previous["continuity_rules"]
    assert result["production"] == previous["production"]
