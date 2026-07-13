from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from stb_studio.constants import WB_CANVAS_SIZE


def _normalize_base_url(value: str) -> str:
    normalized = value.strip().rstrip("/")
    if normalized.endswith("/v1"):
        normalized = normalized[:-3]
    if not normalized.startswith(("http://", "https://")):
        raise ValueError("Provider base URL must start with http:// or https://")
    return normalized


@dataclass(frozen=True, repr=False)
class ProviderConfig:
    base_url: str
    api_key: str
    model: str
    timeout_seconds: int = 300

    def __post_init__(self) -> None:
        object.__setattr__(self, "base_url", _normalize_base_url(self.base_url))
        object.__setattr__(self, "api_key", self.api_key.strip())
        object.__setattr__(self, "model", self.model.strip())
        if not self.api_key:
            raise ValueError("API key must not be empty")
        if not self.model:
            raise ValueError("Provider model must not be empty")
        if self.timeout_seconds < 1:
            raise ValueError("Provider timeout must be positive")

    def __repr__(self) -> str:
        return (
            "ProviderConfig("
            f"base_url={self.base_url!r}, "
            f"model={self.model!r}, "
            f"timeout_seconds={self.timeout_seconds!r}, "
            f"api_key_configured={bool(self.api_key)!r})"
        )


@dataclass(frozen=True)
class StudioConfig:
    provider: ProviderConfig
    width: int = WB_CANVAS_SIZE[0]
    height: int = WB_CANVAS_SIZE[1]
    font_path: str = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def load_config(path: str | Path) -> StudioConfig:
    config_path = Path(path)
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    root = _mapping(raw)
    provider = _mapping(root.get("provider"))
    studio = _mapping(root.get("studio"))

    base_url = os.getenv("STB_API_BASE_URL", str(provider.get("base_url", "")))
    api_key = os.getenv("STB_API_KEY", str(provider.get("api_key", "")))
    model = os.getenv("STB_MODEL", str(provider.get("model", "openai/gpt-image-2")))
    timeout = int(os.getenv("STB_API_TIMEOUT", str(provider.get("timeout_seconds", 300))))

    return StudioConfig(
        provider=ProviderConfig(
            base_url=base_url,
            api_key=api_key,
            model=model,
            timeout_seconds=timeout,
        ),
        width=int(studio.get("width", WB_CANVAS_SIZE[0])),
        height=int(studio.get("height", WB_CANVAS_SIZE[1])),
        font_path=str(studio.get("font_path", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    )


def load_invokeai_provider_config(
    invokeai_root: str | Path,
    *,
    model: str = "openai/gpt-image-2",
    timeout_seconds: int = 300,
) -> ProviderConfig:
    root = Path(invokeai_root)
    secret_path = root / "api_keys.yaml"
    if not secret_path.is_file():
        raise FileNotFoundError(f"InvokeAI secret configuration not found: {secret_path}")
    raw = yaml.safe_load(secret_path.read_text(encoding="utf-8")) or {}
    values = _mapping(raw)
    return ProviderConfig(
        base_url=os.getenv(
            "STB_API_BASE_URL",
            str(values.get("external_openai_base_url", "https://api.openai.com")),
        ),
        api_key=os.getenv("STB_API_KEY", str(values.get("external_openai_api_key", ""))),
        model=os.getenv("STB_MODEL", model),
        timeout_seconds=int(os.getenv("STB_API_TIMEOUT", str(timeout_seconds))),
    )
