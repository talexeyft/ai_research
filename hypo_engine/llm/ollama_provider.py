import json
from typing import Iterator, Optional

import httpx

from .base import LLMProvider, LLMResponse, Message, ToolCall, ToolDefinition


class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.1"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def chat(
        self,
        messages: list[Message],
        tools: Optional[list[ToolDefinition]] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> LLMResponse:
        api_messages = [{"role": m.role if m.role != "tool" else "user", "content": m.content} for m in messages]
        payload: dict = {
            "model": self.model,
            "messages": api_messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if tools:
            payload["tools"] = [self._to_api_tool(t) for t in tools]

        resp = httpx.post(f"{self.base_url}/api/chat", json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()

        msg = data.get("message", {})
        tool_calls = []
        for tc in msg.get("tool_calls", []):
            fn = tc.get("function", {})
            args = fn.get("arguments", {})
            if isinstance(args, str):
                args = json.loads(args)
            tool_calls.append(ToolCall(id=str(len(tool_calls)), name=fn.get("name", ""), arguments=args))

        return LLMResponse(
            content=msg.get("content", ""),
            tool_calls=tool_calls,
            finish_reason="stop",
        )

    def stream_chat(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> Iterator[str]:
        api_messages = [{"role": m.role, "content": m.content} for m in messages if m.role != "tool"]
        payload = {
            "model": self.model,
            "messages": api_messages,
            "stream": True,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        with httpx.stream("POST", f"{self.base_url}/api/chat", json=payload, timeout=120) as resp:
            for line in resp.iter_lines():
                if line:
                    data = json.loads(line)
                    content = data.get("message", {}).get("content", "")
                    if content:
                        yield content

    def _to_api_tool(self, t: ToolDefinition) -> dict:
        return {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            },
        }
