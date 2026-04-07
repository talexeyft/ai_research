from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HYPO_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Директория для хранения проектов (относительно cwd или абсолютный путь)
    projects_dir: Path = Path("projects")

    # LLM настройки
    default_provider: str = "anthropic"
    default_model: str = "claude-opus-4-5"

    # API ключи
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    # Параметры агента
    max_agent_iterations: int = 20
    execution_timeout: int = 300  # секунды

    @property
    def state_file(self) -> Path:
        return self.projects_dir / ".current"

    def get_current_project(self) -> str | None:
        if self.state_file.exists():
            name = self.state_file.read_text().strip()
            return name if name else None
        return None

    def set_current_project(self, name: str) -> None:
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(name)

    def get_project_dir(self, name: str) -> Path:
        return self.projects_dir / name


settings = Settings()
