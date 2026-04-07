from abc import ABC, abstractmethod
from typing import Iterator, Literal, Optional

from pydantic import BaseModel


class ToolCall(BaseModel):
    id: str
    name: str
    arguments: dict


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: dict  # JSON Schema объект


class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str = ""
    tool_calls: Optional[list[ToolCall]] = None
    tool_call_id: Optional[str] = None  # Для role="tool"


class LLMResponse(BaseModel):
    content: str = ""
    tool_calls: list[ToolCall] = []
    finish_reason: str = "stop"
    usage: dict = {}


class LLMProvider(ABC):
    """Базовый класс для всех LLM-провайдеров."""

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        tools: Optional[list[ToolDefinition]] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> LLMResponse:
        """Синхронный chat completion с опциональным tool use."""

    @abstractmethod
    def stream_chat(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> Iterator[str]:
        """Стриминг ответа (только текст)."""

    def simple_chat(self, prompt: str, system: str = "") -> str:
        """Удобный метод для простых text-запросов."""
        messages = []
        if system:
            messages.append(Message(role="system", content=system))
        messages.append(Message(role="user", content=prompt))
        return self.chat(messages).content
