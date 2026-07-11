from __future__ import annotations

import base64
import hashlib
import time
from io import BytesIO
from typing import Any, Protocol

import requests
from PIL import Image, ImageColor, ImageDraw

from stb_studio.config import ProviderConfig
from stb_studio.strategies import CardStrategy


class ProviderRequestError(RuntimeError):
    """A secret-safe external image provider failure."""


class BackgroundProvider(Protocol):
    def generate_background(
        self,
        prompt: str,
        width: int,
        height: int,
        *,
        strategy: CardStrategy | None = None,
    ) -> Image.Image: ...


class ImageProvider:
    def __init__(
        self,
        config: ProviderConfig,
        *,
        session: requests.Session | Any | None = None,
        retry_delays: tuple[float, ...] = (1.0, 3.0),
    ) -> None:
        self._config = config
        self._session = session or requests.Session()
        self._retry_delays = retry_delays

    def _safe_response_text(self, text: str) -> str:
        sanitized = text.replace(self._config.api_key, "[REDACTED]")
        return sanitized[:500]

    def generate_background(
        self,
        prompt: str,
        width: int,
        height: int,
        *,
        strategy: CardStrategy | None = None,
    ) -> Image.Image:
        del strategy
        url = f"{self._config.base_url}/v1/images/generations"
        payload = {
            "model": self._config.model,
            "prompt": prompt,
            "n": 1,
            "size": f"{width}x{height}",
            "response_format": "b64_json",
        }
        headers = {"Authorization": f"Bearer {self._config.api_key}"}
        attempts = len(self._retry_delays) + 1

        for attempt in range(attempts):
            try:
                response = self._session.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self._config.timeout_seconds,
                )
            except (requests.Timeout, requests.ConnectionError) as error:
                if attempt < len(self._retry_delays):
                    time.sleep(self._retry_delays[attempt])
                    continue
                raise ProviderRequestError(f"Image provider request failed after {attempts} attempts: {type(error).__name__}") from error

            if response.ok:
                try:
                    response_payload = response.json()
                    encoded = response_payload["data"][0]["b64_json"]
                    image_bytes = base64.b64decode(encoded, validate=True)
                    with Image.open(BytesIO(image_bytes)) as image:
                        return image.convert("RGB")
                except (KeyError, IndexError, TypeError, ValueError, OSError) as error:
                    raise ProviderRequestError("Image provider returned invalid image data") from error

            retryable = response.status_code in {429, 502, 503, 504}
            if retryable and attempt < len(self._retry_delays):
                time.sleep(self._retry_delays[attempt])
                continue
            details = self._safe_response_text(response.text)
            suffix = f": {details}" if details else ""
            raise ProviderRequestError(f"Image provider returned HTTP {response.status_code}{suffix}")

        raise ProviderRequestError("Image provider request failed")


class OfflineBackgroundProvider:
    def generate_background(
        self,
        prompt: str,
        width: int,
        height: int,
        *,
        strategy: CardStrategy | None = None,
    ) -> Image.Image:
        if width < 1 or height < 1:
            raise ValueError("Background dimensions must be positive")
        digest = hashlib.sha256(prompt.encode("utf-8")).digest()
        if strategy:
            colors = [ImageColor.getrgb(value) for value in strategy.palette]
        else:
            colors = [
                (digest[0], digest[1], digest[2]),
                (digest[3], digest[4], digest[5]),
                (digest[6], digest[7], digest[8]),
            ]

        image = Image.new("RGB", (width, height), colors[0])
        pixels = image.load()
        for y in range(height):
            t = y / max(1, height - 1)
            for x in range(width):
                horizontal = x / max(1, width - 1)
                mix = min(1.0, max(0.0, t * 0.75 + horizontal * 0.25))
                pixels[x, y] = tuple(
                    round(colors[0][channel] * (1 - mix) + colors[2][channel] * mix)
                    for channel in range(3)
                )

        draw = ImageDraw.Draw(image, "RGBA")
        accent = colors[1]
        draw.ellipse(
            (int(width * 0.62), int(height * 0.08), int(width * 1.08), int(height * 0.52)),
            fill=accent + (45,),
        )
        draw.rounded_rectangle(
            (int(width * -0.08), int(height * 0.67), int(width * 0.52), int(height * 1.05)),
            radius=max(8, int(width * 0.08)),
            fill=accent + (34,),
        )
        return image
