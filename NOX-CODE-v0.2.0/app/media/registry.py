from __future__ import annotations

from typing import Any


def capabilities() -> list[dict[str, Any]]:
    return [
        {"name": "subtitles", "status": "available", "provider": "local SRT formatter"},
        {"name": "images", "status": "not_configured", "provider": None},
        {"name": "voice", "status": "not_configured", "provider": None},
        {"name": "music", "status": "not_configured", "provider": None},
        {"name": "sound_effects", "status": "not_configured", "provider": None},
        {"name": "animation_2d", "status": "not_configured", "provider": None},
        {"name": "animation_3d", "status": "not_configured", "provider": None},
        {"name": "video", "status": "not_configured", "provider": None},
    ]
