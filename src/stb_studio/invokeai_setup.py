from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class InvokeAiPatchReport:
    root: Path
    changed_files: int
    files: tuple[Path, ...]


def load_model_catalog(path: str | Path) -> list[dict[str, Any]]:
    value = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    models = value.get("models") if isinstance(value, dict) else None
    if not isinstance(models, list) or not models:
        raise ValueError("Model catalog must contain a non-empty models list")
    required = {"key", "name", "provider_model_id", "modes", "supports_reference_images"}
    for model in models:
        if not isinstance(model, dict) or not required.issubset(model):
            raise ValueError("Model catalog contains an invalid model entry")
    return models


def build_model_install_payload(model: dict[str, Any]) -> dict[str, Any]:
    is_gpt_image = model["provider_model_id"] == "openai/gpt-image-2"
    aspect_ratio_sizes = {"1:1": {"width": 1024, "height": 1024}}
    if is_gpt_image:
        aspect_ratio_sizes.update(
            {
                "2:3": {"width": 1024, "height": 1536},
                "3:2": {"width": 1536, "height": 1024},
            }
        )
    return {
        "key": model["key"],
        "name": model["name"],
        "description": f"{model['name']} via Provod OpenAI-compatible image API.",
        "capabilities": {
            "modes": list(model["modes"]),
            "supports_reference_images": bool(model["supports_reference_images"]),
            "supports_negative_prompt": True,
            "supports_seed": False,
            "supports_guidance": False,
            "supports_steps": False,
            "max_images_per_request": 1,
            "allowed_aspect_ratios": list(aspect_ratio_sizes),
            "aspect_ratio_sizes": aspect_ratio_sizes,
            "mask_format": "none",
        },
        "default_settings": {"width": 1024, "height": 1024, "num_images": 1},
        "panel_schema": None,
        "tags": ["provod"],
    }


def _write_patched(path: Path, content: str) -> None:
    backup = path.with_name(path.name + ".stb-original")
    if not backup.exists():
        shutil.copy2(path, backup)
    path.write_text(content, encoding="utf-8")


def _patch_openai_provider(path: Path) -> bool:
    content = path.read_text(encoding="utf-8")
    if "use_provod_compat" in content and 'model_name = model_id.rsplit("/", 1)[-1]' in content:
        return False

    original = (
        "model_id = request.model.provider_model_id\n"
        "        is_gpt_image = model_id in self._GPT_IMAGE_MODELS\n"
        "        timeout = self._MODEL_TIMEOUTS.get(model_id, self._DEFAULT_TIMEOUT)"
    )
    replacement = (
        "model_id = request.model.provider_model_id\n"
        '        model_name = model_id.rsplit("/", 1)[-1]\n'
        "        is_gpt_image = model_name in self._GPT_IMAGE_MODELS\n"
        "        timeout = self._MODEL_TIMEOUTS.get(model_name, self._DEFAULT_TIMEOUT)"
    )
    if original not in content:
        raise RuntimeError(f"InvokeAI OpenAI provider does not match 6.13.6: {path}")
    content = content.replace(original, replacement, 1)

    header_line = '        headers = {"Authorization": f"Bearer {api_key}"}\n'
    if header_line not in content:
        raise RuntimeError(f"InvokeAI OpenAI provider header block not found: {path}")
    content = content.replace(
        header_line,
        header_line + '        use_provod_compat = "api.provod.ai" in base_url\n',
        1,
    )
    content, replacements = re.subn(
        r'(?m)^(?P<indent>\s*)if is_gpt_image:\n(?P<body>\s*(?:payload|data)\["output_format"\] = "png")',
        r'\g<indent>if is_gpt_image and not use_provod_compat:\n\g<body>',
        content,
    )
    if replacements != 2:
        raise RuntimeError(f"Expected two GPT Image response-format blocks in {path}, found {replacements}")
    _write_patched(path, content)
    return True


def _patch_dependencies(path: Path) -> bool:
    content = path.read_text(encoding="utf-8")
    marker = 'configured_external_providers.discard("openai")'
    if marker in content:
        return False
    target = "        sync_configured_external_starter_models(\n"
    if target not in content:
        raise RuntimeError(f"InvokeAI starter model sync block not found: {path}")
    insertion = (
        '        if "api.provod.ai" in (config.external_openai_base_url or ""):\n'
        '            configured_external_providers.discard("openai")\n'
    )
    content = content.replace(target, insertion + target, 1)
    _write_patched(path, content)
    return True


def patch_invokeai_tree(invokeai_package_root: str | Path) -> InvokeAiPatchReport:
    root = Path(invokeai_package_root)
    targets = (
        (
            root / "app/services/external_generation/providers/openai.py",
            _patch_openai_provider,
        ),
        (root / "app/api/dependencies.py", _patch_dependencies),
    )
    changed: list[Path] = []
    for path, patcher in targets:
        if not path.is_file():
            raise FileNotFoundError(f"InvokeAI patch target not found: {path}")
        if patcher(path):
            changed.append(path)
    return InvokeAiPatchReport(root=root, changed_files=len(changed), files=tuple(changed))
