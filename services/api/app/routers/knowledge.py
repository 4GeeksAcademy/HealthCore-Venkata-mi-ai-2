"""Coordinator knowledge assistant — answers from the HealthCore policy knowledge base."""

from __future__ import annotations

import importlib
import logging
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from app.core.rate_limit import UNAVAILABLE_DETAIL, enforce_model_rate_limit
from app.deps.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def _rag_pipeline() -> ModuleType:
    # Local runs: walk up to the monorepo root. In Compose the repo is on PYTHONPATH (/repo).
    for parent in Path(__file__).resolve().parents:
        if (parent / "data" / "pipelines" / "rag.py").is_file():
            if str(parent) not in sys.path:
                sys.path.insert(0, str(parent))
            break
    return importlib.import_module("data.pipelines.rag")


def _classify_input(question: str) -> Any:
    for parent in Path(__file__).resolve().parents:
        services = parent / "services"
        if (services / "knowledge_agent" / "guardrails" / "input.py").is_file():
            if str(services) not in sys.path:
                sys.path.insert(0, str(services))
            break
    module = importlib.import_module("knowledge_agent.guardrails.input")
    return module.classify_input(question)


class KnowledgeQuery(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value.strip()


class KnowledgeAnswer(BaseModel):
    answer: str


@router.post("/query", response_model=KnowledgeAnswer)
def post_knowledge_query(
    body: KnowledgeQuery,
    _user: dict = Depends(get_current_user),
) -> KnowledgeAnswer:
    enforce_model_rate_limit(_user)
    try:
        decision = _classify_input(body.question)
    except Exception as exc:
        logger.error("Knowledge input check failed (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=UNAVAILABLE_DETAIL,
        ) from exc
    logger.info(
        "knowledge input action=%s rule=%s chars=%d",
        decision.action,
        decision.rule_id,
        len(body.question),
    )
    if decision.action == "block":
        return KnowledgeAnswer(answer=decision.answer or UNAVAILABLE_DETAIL)
    pipeline = _rag_pipeline()
    try:
        answer = pipeline.query(body.question)
    except pipeline.KnowledgeBaseUnavailable as exc:
        logger.error("Knowledge assistant unavailable (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=UNAVAILABLE_DETAIL,
        ) from exc
    except Exception as exc:
        logger.error("Knowledge query failed (%s)", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=UNAVAILABLE_DETAIL,
        ) from exc
    return KnowledgeAnswer(answer=answer)
