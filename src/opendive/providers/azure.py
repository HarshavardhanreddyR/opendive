"""Azure OpenAI and Azure AI Foundry models through Azure's OpenAI v1 API.

Set OPENDIVE_AZURE_BASE_URL to your resource's endpoint, for example
https://NAME.openai.azure.com/openai/v1, and AZURE_OPENAI_API_KEY. The model
part of the spec is your deployment name: azure:my-gpt-deployment."""

from __future__ import annotations

from .base import ProviderError
from .openai_compatible import OpenAICompatibleProvider


class AzureProvider(OpenAICompatibleProvider):
    vendor = "azure"

    def headers(self) -> dict[str, str]:
        if not self.base_url:
            raise ProviderError("no Azure endpoint (set OPENDIVE_AZURE_BASE_URL, e.g. https://NAME.openai.azure.com/openai/v1)")
        if not self._key:
            raise ProviderError("no Azure key (set AZURE_OPENAI_API_KEY)")
        # Azure reads the key from `api-key`, not a bearer token.
        return {"content-type": "application/json", "api-key": self._key}


def create(model: str, config) -> AzureProvider:
    return AzureProvider(model, config.api_key("azure"), config.base_url("azure"), vendor="azure")
