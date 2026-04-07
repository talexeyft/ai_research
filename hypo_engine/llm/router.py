from typing import Optional

from ..config import Settings, settings as default_settings
from .base import LLMProvider
from .anthropic_provider import AnthropicProvider
from .openai_provider import OpenAIProvider
from .ollama_provider import OllamaProvider


class ModelRouter:
    """Выбирает и создаёт LLM-провайдера на основе конфигурации."""

    def __init__(self, settings: Settings = default_settings):
        self.settings = settings
        self._cache: dict[str, LLMProvider] = {}

    def get(self, provider: Optional[str] = None, model: Optional[str] = None) -> LLMProvider:
        provider = provider or self.settings.default_provider
        key = f"{provider}:{model or ''}"
        if key not in self._cache:
            self._cache[key] = self._create(provider, model)
        return self._cache[key]

    def _create(self, provider: str, model: Optional[str]) -> LLMProvider:
        if provider == "anthropic":
            if not self.settings.anthropic_api_key:
                raise ValueError("HYPO_ANTHROPIC_API_KEY не задан. Добавьте в .env файл.")
            return AnthropicProvider(
                api_key=self.settings.anthropic_api_key,
                model=model or self.settings.default_model,
            )
        elif provider == "openai":
            if not self.settings.openai_api_key:
                raise ValueError("HYPO_OPENAI_API_KEY не задан. Добавьте в .env файл.")
            return OpenAIProvider(
                api_key=self.settings.openai_api_key,
                model=model or "gpt-4o",
            )
        elif provider == "ollama":
            return OllamaProvider(
                base_url=self.settings.ollama_base_url,
                model=model or self.settings.ollama_model,
            )
        else:
            raise ValueError(f"Неизвестный провайдер: {provider}. Доступны: anthropic, openai, ollama")


def get_router(settings: Settings = default_settings) -> ModelRouter:
    return ModelRouter(settings)
