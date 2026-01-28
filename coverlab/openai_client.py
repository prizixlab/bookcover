from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List

from openai import OpenAI
from openai import OpenAIError


@dataclass
class OpenAIConfig:
    text_model: str
    image_model: str
    max_retries: int = 3
    timeout_s: int = 60


class OpenAIClient:
    def __init__(self, config: OpenAIConfig) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not set. Please add it to your environment.")
        self._client = OpenAI(api_key=api_key, timeout=config.timeout_s)
        self._config = config

    def _with_retries(self, func, *args, **kwargs):
        last_error: Exception | None = None
        for attempt in range(1, self._config.max_retries + 1):
            try:
                return func(*args, **kwargs)
            except OpenAIError as exc:
                last_error = exc
                wait = min(2**attempt, 10)
                time.sleep(wait)
        raise RuntimeError(f"OpenAI request failed after retries: {last_error}")

    def generate_concepts(self, prompt: str) -> Dict[str, Any]:
        def _request():
            return self._client.responses.create(
                model=self._config.text_model,
                input=[
                    {
                        "role": "system",
                        "content": (
                            "You are a helpful assistant that returns strict JSON only. "
                            "Do not include markdown or commentary."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )

        response = self._with_retries(_request)
        text = response.output_text
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "Failed to parse JSON from model response. Try regenerating."
            ) from exc

    def generate_images(self, prompt: str, negative_prompt: str, size: str, n: int) -> List[bytes]:
        def _request():
            return self._client.images.generate(
                model=self._config.image_model,
                prompt=prompt,
                size=size,
                n=n,
                response_format="b64_json",
                negative_prompt=negative_prompt or None,
            )

        response = self._with_retries(_request)
        images: List[bytes] = []
        for item in response.data:
            images.append(base64.b64decode(item.b64_json))
        return images
