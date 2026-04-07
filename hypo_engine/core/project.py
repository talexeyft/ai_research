from datetime import datetime
import uuid

from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    default_provider: str = "anthropic"
    # Настройки провайдеров: {"anthropic": {"model": "..."}, "openai": {"model": "..."}}
    providers: dict[str, dict] = Field(default_factory=dict)


class ResearchProject(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    research_question: str
    context: str = ""
    stage_ids: list[str] = Field(default_factory=list)
    llm_config: LLMConfig = Field(default_factory=LLMConfig)
    created_at: datetime = Field(default_factory=datetime.utcnow)
