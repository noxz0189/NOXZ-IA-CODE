from __future__ import annotations

from typing import Any, Protocol


class MediaAdapter(Protocol):
    """Contract for future image, audio, animation, or video providers."""

    async def generate(self, request: dict[str, Any]) -> dict[str, Any]:
        """Return provider metadata and an asset reference, never a fake asset."""
        ...
