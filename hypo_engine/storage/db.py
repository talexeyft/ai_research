from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from ..core import (
    HypothesisNode, HypothesisStatus, LLMConfig,
    ResearchProject, Stage, StageMode, StageStatus,
)
from .models import Base, HypothesisModel, ProjectModel, StageModel


class Database:
    """CRUD-операции для проекта, этапов и гипотез."""

    def __init__(self, db_path: Path):
        self.engine = create_engine(f"sqlite:///{db_path}", echo=False)
        Base.metadata.create_all(self.engine)

    def _session(self) -> Session:
        return Session(self.engine)

    # ── Projects ──────────────────────────────────────────────────────────────

    def save_project(self, project: ResearchProject) -> None:
        with self._session() as s:
            existing = s.get(ProjectModel, project.id)
            data = dict(
                id=project.id,
                name=project.name,
                research_question=project.research_question,
                context=project.context,
                stage_ids=project.stage_ids,
                llm_config=project.llm_config.model_dump(),
                created_at=project.created_at,
            )
            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
            else:
                s.add(ProjectModel(**data))
            s.commit()

    def get_project(self, project_id: str) -> Optional[ResearchProject]:
        with self._session() as s:
            row = s.get(ProjectModel, project_id)
            return self._project_from_row(row) if row else None

    def get_project_by_name(self, name: str) -> Optional[ResearchProject]:
        with self._session() as s:
            row = s.query(ProjectModel).filter_by(name=name).first()
            return self._project_from_row(row) if row else None

    def list_projects(self) -> list[ResearchProject]:
        with self._session() as s:
            rows = s.query(ProjectModel).order_by(ProjectModel.created_at.desc()).all()
            return [self._project_from_row(r) for r in rows]

    def _project_from_row(self, row: ProjectModel) -> ResearchProject:
        return ResearchProject(
            id=row.id,
            name=row.name,
            research_question=row.research_question or "",
            context=row.context or "",
            stage_ids=row.stage_ids or [],
            llm_config=LLMConfig(**(row.llm_config or {})),
            created_at=row.created_at or datetime.utcnow(),
        )

    # ── Stages ────────────────────────────────────────────────────────────────

    def save_stage(self, stage: Stage) -> None:
        with self._session() as s:
            existing = s.get(StageModel, stage.id)
            data = dict(
                id=stage.id,
                project_id=stage.project_id,
                order=stage.order,
                title=stage.title,
                description=stage.description,
                mode=stage.mode.value,
                status=stage.status.value,
                root_hypothesis_id=stage.root_hypothesis_id,
                artifacts=stage.artifacts,
                created_at=stage.created_at,
            )
            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
            else:
                s.add(StageModel(**data))
            s.commit()

    def get_stage(self, stage_id: str) -> Optional[Stage]:
        with self._session() as s:
            row = s.get(StageModel, stage_id)
            return self._stage_from_row(row) if row else None

    def list_stages(self, project_id: str) -> list[Stage]:
        with self._session() as s:
            rows = (
                s.query(StageModel)
                .filter_by(project_id=project_id)
                .order_by(StageModel.order)
                .all()
            )
            return [self._stage_from_row(r) for r in rows]

    def delete_stage(self, stage_id: str) -> None:
        with self._session() as s:
            # Удаляем гипотезы этапа
            s.query(HypothesisModel).filter_by(stage_id=stage_id).delete()
            row = s.get(StageModel, stage_id)
            if row:
                s.delete(row)
            s.commit()

    def _stage_from_row(self, row: StageModel) -> Stage:
        return Stage(
            id=row.id,
            project_id=row.project_id,
            order=row.order,
            title=row.title,
            description=row.description or "",
            mode=StageMode(row.mode),
            status=StageStatus(row.status),
            root_hypothesis_id=row.root_hypothesis_id,
            artifacts=row.artifacts or [],
            created_at=row.created_at or datetime.utcnow(),
        )

    # ── Hypotheses ────────────────────────────────────────────────────────────

    def save_hypothesis(self, node: HypothesisNode) -> None:
        with self._session() as s:
            existing = s.get(HypothesisModel, node.id)
            data = dict(
                id=node.id,
                stage_id=node.stage_id,
                parent_id=node.parent_id,
                upstream_hypothesis_id=node.upstream_hypothesis_id,
                title=node.title,
                description=node.description,
                status=node.status.value,
                verification_plan=node.verification_plan,
                results_summary=node.results_summary,
                metrics=node.metrics,
                tags=node.tags,
                feature_flags=node.feature_flags,
                created_at=node.created_at,
                updated_at=datetime.utcnow(),
            )
            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
            else:
                s.add(HypothesisModel(**data))
            s.commit()

    def get_hypothesis(self, hyp_id: str) -> Optional[HypothesisNode]:
        with self._session() as s:
            row = s.get(HypothesisModel, hyp_id)
            return self._hyp_from_row(row) if row else None

    def list_hypotheses(self, stage_id: str) -> list[HypothesisNode]:
        with self._session() as s:
            rows = (
                s.query(HypothesisModel)
                .filter_by(stage_id=stage_id)
                .order_by(HypothesisModel.created_at)
                .all()
            )
            return [self._hyp_from_row(r) for r in rows]

    def delete_hypothesis(self, hyp_id: str) -> None:
        with self._session() as s:
            row = s.get(HypothesisModel, hyp_id)
            if row:
                s.delete(row)
            s.commit()

    def _hyp_from_row(self, row: HypothesisModel) -> HypothesisNode:
        return HypothesisNode(
            id=row.id,
            stage_id=row.stage_id,
            parent_id=row.parent_id,
            upstream_hypothesis_id=row.upstream_hypothesis_id,
            title=row.title,
            description=row.description or "",
            status=HypothesisStatus(row.status),
            verification_plan=row.verification_plan or "",
            results_summary=row.results_summary,
            metrics=row.metrics or {},
            tags=row.tags or [],
            feature_flags=row.feature_flags or [],
            created_at=row.created_at or datetime.utcnow(),
            updated_at=row.updated_at or datetime.utcnow(),
        )
