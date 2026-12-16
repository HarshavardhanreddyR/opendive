"""Sarvam AI chat models (sarvam-105b, sarvam-105b-conversations), streamed.

Sarvam's /v1/chat/completions takes the OpenAI Chat Completions format. Its
models are built for Indian languages. They read text only, so they plan from
the CLI and browser text tools (opendive do), not from screenshots."""

from __future__ import annotations

from typing import Sequence

from .base import Frame, Message, ProviderError
from .openai_compatible import OpenAICompatibleProvider


class SarvamProvider(OpenAICompatibleProvider):
    vendor = "sarvam"
    supports_images = False

    def __init__(self, model: str, api_key: str | None, base_url: str):
        # Speech and translation live at the host root; chat lives under /v1.
        root = base_url.rstrip("/")
        super().__init__(model, api_key, root if root.endswith("/v1") else f"{root}/v1")

    def headers(self) -> dict[str, str]:
        if not self._key:
            raise ProviderError("no Sarvam API key (set SARVAM_API_KEY)")
        h = super().headers()
        h["api-subscription-key"] = self._key
        return h

    def payload(self, messages: list[Message], images: Sequence[Frame], max_tokens: int) -> dict:
        p = super().payload(messages, (), max_tokens)
        p.pop("stream_options", None)
        # Reasoning delays the first command line; plans here are short.
        p["reasoning_effort"] = None
        return p


def create(model: str, config) -> SarvamProvider:
    return SarvamProvider(model, config.api_key("sarvam"), config.base_url("sarvam"))
