from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from pydantic import BaseModel, Field


class ToneSettings(BaseModel):
    dark_light: int = Field(50, ge=0, le=100)
    spicy_clean: int = Field(50, ge=0, le=100)
    minimal_ornate: int = Field(50, ge=0, le=100)
    modern_classic: int = Field(50, ge=0, le=100)


class BookMetadata(BaseModel):
    title: str
    subtitle: Optional[str]
    author: str
    language: str
    genre: str
    custom_genre: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    avoid: List[str] = Field(default_factory=list)
    trim_size: str
    custom_width_px: Optional[int] = None
    custom_height_px: Optional[int] = None
    tones: ToneSettings


class CoverConcept(BaseModel):
    title: str
    art_direction: str
    color_palette: str
    typography: str
    negative_constraints: List[str]


class ConceptResponse(BaseModel):
    concepts: List[CoverConcept]


class CoverGenerationRequest(BaseModel):
    metadata: BookMetadata
    concept: CoverConcept
    prompt: str
    negative_prompt: str
    size: str
    num_images: int
    reference_images: List[Path] = Field(default_factory=list)


class CoverImageResult(BaseModel):
    image_path: Path
    overlay_path: Optional[Path] = None
    prompt: str
    negative_prompt: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExportPayload(BaseModel):
    book_slug: str
    timestamp: str
    concept: CoverConcept
    metadata: BookMetadata
    prompt: str
    negative_prompt: str
    image_path: Path
    overlay_path: Optional[Path] = None


class SessionHistoryRecord(BaseModel):
    timestamp: str
    event: str
    payload: dict[str, Any]
