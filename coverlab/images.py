from __future__ import annotations

import io
from pathlib import Path
from typing import Iterable

from PIL import Image


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def save_image_bytes(image_bytes: bytes, path: Path) -> Path:
    ensure_dir(path.parent)
    image = Image.open(io.BytesIO(image_bytes))
    image.save(path, format="PNG")
    return path


def load_image(path: Path) -> Image.Image:
    return Image.open(path)


def save_reference_images(files: Iterable[bytes], target_dir: Path) -> list[Path]:
    ensure_dir(target_dir)
    paths: list[Path] = []
    for idx, data in enumerate(files, start=1):
        out_path = target_dir / f"reference_{idx}.png"
        save_image_bytes(data, out_path)
        paths.append(out_path)
    return paths
