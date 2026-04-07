from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class ProjectModel(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    research_question = Column(Text, default="")
    context = Column(Text, default="")
    stage_ids = Column(JSON, default=list)
    llm_config = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


class StageModel(Base):
    __tablename__ = "stages"

    id = Column(String, primary_key=True)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    order = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    mode = Column(String, nullable=False)
    status = Column(String, nullable=False)
    root_hypothesis_id = Column(String, nullable=True)
    artifacts = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)


class HypothesisModel(Base):
    __tablename__ = "hypotheses"

    id = Column(String, primary_key=True)
    stage_id = Column(String, ForeignKey("stages.id"), nullable=False)
    parent_id = Column(String, nullable=True)
    upstream_hypothesis_id = Column(String, nullable=True)
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    status = Column(String, nullable=False)
    verification_plan = Column(Text, default="")
    results_summary = Column(Text, nullable=True)
    metrics = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    feature_flags = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
