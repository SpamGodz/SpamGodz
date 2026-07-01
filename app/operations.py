from __future__ import annotations

import hashlib
import re
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(tags=["operations"])

_WORD_RE = re.compile(r"\b\w+\b", flags=re.UNICODE)


class ProcessDocRequest(BaseModel):
    document: str = Field(..., description="Raw document text to process.")
    normalize_whitespace: bool = Field(
        default=True,
        description="Collapse runs of whitespace and trim before analysis.",
    )


class ProcessDocStats(BaseModel):
    characters: int
    words: int
    lines: int
    sha256: str


class ProcessDocResponse(BaseModel):
    kind: Literal["operations.process_doc"] = "operations.process_doc"
    normalized_document: str
    stats: ProcessDocStats


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@router.post(
    "/operations:process-doc",
    response_model=ProcessDocResponse,
    summary="Process a document",
)
def process_doc(payload: ProcessDocRequest) -> ProcessDocResponse:
    text = _normalize(payload.document) if payload.normalize_whitespace else payload.document
    stats = ProcessDocStats(
        characters=len(text),
        words=len(_WORD_RE.findall(text)),
        lines=(text.count("\n") + 1) if text else 0,
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )
    return ProcessDocResponse(normalized_document=text, stats=stats)
