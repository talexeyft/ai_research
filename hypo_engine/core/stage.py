from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, Field

from .states import StageMode, StageStatus


class Stage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str
    order: int
    title: str
    description: str = ""
    mode: StageMode = StageMode.TREE
    status: StageStatus = StageStatus.DRAFT
    # Корень дерева гипотез (None для SINGLE до первого запуска)
    root_hypothesis_id: Optional[str] = None
    # Ключевые артефакты (имена файлов), которые наследуются следующими этапами
    artifacts: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
