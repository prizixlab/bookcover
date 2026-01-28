from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont


@dataclass
class FontPreset:
    name: str
    font_path: Optional[str]


FONT_PRESETS = {
    "Serif": FontPreset("Serif", None),
    "Sans": FontPreset("Sans", None),
    "Display": FontPreset("Display", None),
}


def _load_font(size: int, preset: str) -> ImageFont.ImageFont:
    font_name = preset.lower()
    candidates = [
        "DejaVuSerif.ttf" if "serif" in font_name else "DejaVuSans.ttf",
        "DejaVuSans.ttf",
        "Arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def apply_typography(
    image: Image.Image,
    title: str,
    author: str,
    preset: str,
) -> Image.Image:
    width, height = image.size
    draw = ImageDraw.Draw(image)

    title_font = _load_font(size=max(36, width // 12), preset=preset)
    author_font = _load_font(size=max(24, width // 20), preset=preset)

    title_y = height * 0.15
    author_y = height * 0.82

    _draw_centered_text(draw, title, title_font, width, title_y)
    _draw_centered_text(draw, author, author_font, width, author_y)
    return image


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    width: int,
    y: float,
) -> None:
    text_width, text_height = draw.textbbox((0, 0), text, font=font)[2:]
    x = (width - text_width) / 2
    shadow_offset = 2
    draw.text((x + shadow_offset, y + shadow_offset), text, font=font, fill="black")
    draw.text((x, y), text, font=font, fill="white")
