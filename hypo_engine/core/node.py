from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, Field

from .states import HypothesisStatus


class HypothesisNode(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    stage_id: str
    parent_id: Optional[str] = None
    # Ссылка на гипотезу из предыдущего этапа (cross-stage link)
    upstream_hypothesis_id: Optional[str] = None

    title: str
    description: str
    status: HypothesisStatus = HypothesisStatus.DRAFT
    verification_plan: str = ""
    results_summary: Optional[str] = None
    metrics: dict = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    feature_flags: list[str] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
