from __future__ import annotations

from typing import Iterable

from .models import BookMetadata, CoverConcept


LANGUAGE_MARKETS = {
    "EN": "English-language market",
    "DE": "German-language market",
    "FR": "French-language market",
    "IT": "Italian-language market",
    "ES": "Spanish-language market",
    "PT": "Portuguese-language market",
}


def _join_list(items: Iterable[str]) -> str:
    return ", ".join([item for item in items if item])


def build_concept_prompt(metadata: BookMetadata) -> str:
    genre = metadata.custom_genre or metadata.genre
    keywords = _join_list(metadata.keywords)
    avoid = _join_list(metadata.avoid)
    language = LANGUAGE_MARKETS.get(metadata.language, metadata.language)

    return (
        "You are a senior art director for book covers. "
        "Generate 10 distinct cover concepts. Each concept must include: "
        "(1) a concept title, "
        "(2) 1-2 sentence art direction, "
        "(3) color palette suggestion, "
        "(4) typography suggestion, "
        "(5) three negative constraints. "
        "Concepts must be genre-agnostic and work for both fiction and nonfiction. "
        "Avoid referencing real book covers or trademarked IP.\n\n"
        f"Book title: {metadata.title}\n"
        f"Subtitle: {metadata.subtitle or 'N/A'}\n"
        f"Author: {metadata.author}\n"
        f"Market: {language}\n"
        f"Genre: {genre}\n"
        f"Keywords/tropes: {keywords or 'None'}\n"
        f"Avoid list: {avoid or 'None'}\n"
        "Return JSON with a top-level key 'concepts' containing an array of 10 items."
    )


def build_image_prompt(
    metadata: BookMetadata,
    concept: CoverConcept,
    tone_summary: str,
    reference_note: str,
) -> tuple[str, str]:
    genre = metadata.custom_genre or metadata.genre
    keywords = _join_list(metadata.keywords)
    avoid = _join_list(metadata.avoid)
    language = LANGUAGE_MARKETS.get(metadata.language, metadata.language)

    positive_prompt = (
        "Book cover design, front cover only, high-quality illustration or photography. "
        f"Concept title: {concept.title}. "
        f"Art direction: {concept.art_direction}. "
        f"Color palette: {concept.color_palette}. "
        f"Typography guidance: {concept.typography}. "
        f"Genre: {genre}. Market: {language}. "
        f"Tone: {tone_summary}. "
        f"Keywords/tropes: {keywords or 'None'}. "
        f"Trim size: {metadata.trim_size}. "
        f"{reference_note}"
        "Compose with clear focal point and safe margins."
    )

    negative_prompt = _join_list(concept.negative_constraints)
    if avoid:
        negative_prompt = f"{negative_prompt}, {avoid}" if negative_prompt else avoid

    return positive_prompt, negative_prompt


def summarize_tones(metadata: BookMetadata) -> str:
    tones = metadata.tones
    return (
        f"Dark-Light {tones.dark_light}/100, "
        f"Spicy-Clean {tones.spicy_clean}/100, "
        f"Minimal-Ornate {tones.minimal_ornate}/100, "
        f"Modern-Classic {tones.modern_classic}/100"
    )
