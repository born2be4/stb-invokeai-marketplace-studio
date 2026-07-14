from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Iterable, Sequence
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image


CANVAS_PROJECT_VERSION = 1
INVOKEAI_APP_VERSION = "6.13.6"


@dataclass(frozen=True)
class LayerAsset:
    name: str
    image: Image.Image
    opacity: float = 1.0
    is_locked: bool = False
    is_enabled: bool = True


@dataclass(frozen=True)
class InvkValidationReport:
    path: Path
    project_name: str
    width: int
    height: int
    layer_count: int
    image_names: tuple[str, ...]


def _slug(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return normalized or "layer"


def _state_id(prefix: str) -> str:
    return f"{prefix}:{uuid4().hex[:10]}"


def _json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8")


def _png_bytes(image: Image.Image) -> bytes:
    output = BytesIO()
    image.convert("RGBA").save(output, format="PNG", optimize=True)
    return output.getvalue()


def _aspect_ratio_id(width: int, height: int) -> str:
    ratios = {
        (1, 1): "1:1",
        (2, 3): "2:3",
        (3, 4): "3:4",
        (9, 16): "9:16",
    }
    for (ratio_width, ratio_height), ratio_id in ratios.items():
        if width * ratio_height == height * ratio_width:
            return ratio_id
    return "Free"


def _build_canvas_state(
    layers: Sequence[LayerAsset],
    width: int,
    height: int,
) -> tuple[dict[str, object], list[tuple[str, bytes]]]:
    raster_layers: list[dict[str, object]] = []
    embedded_images: list[tuple[str, bytes]] = []

    for index, layer in enumerate(layers, start=1):
        if layer.image.size != (width, height):
            raise ValueError(
                f"Layer {layer.name!r} size {layer.image.size} must match project size {(width, height)}"
            )
        if not layer.name.strip():
            raise ValueError("Layer names must not be empty")
        if not 0 <= layer.opacity <= 1:
            raise ValueError(f"Layer {layer.name!r} opacity must be between 0 and 1")

        layer_id = _state_id("raster_layer")
        object_id = _state_id("image")
        image_name = f"stb-{index:02d}-{_slug(layer.name)}-{uuid4().hex[:12]}.png"
        embedded_images.append((image_name, _png_bytes(layer.image)))
        raster_layers.append(
            {
                "id": layer_id,
                "type": "raster_layer",
                "name": layer.name,
                "isEnabled": layer.is_enabled,
                "isLocked": layer.is_locked,
                "isTransparencyLocked": False,
                "position": {"x": 0, "y": 0},
                "opacity": layer.opacity,
                "objects": [
                    {
                        "id": object_id,
                        "type": "image",
                        "image": {
                            "image_name": image_name,
                            "width": width,
                            "height": height,
                        },
                    }
                ],
            }
        )

    selected = {
        "id": raster_layers[-1]["id"],
        "type": "raster_layer",
    }
    ratio_id = _aspect_ratio_id(width, height)
    state: dict[str, object] = {
        "rasterLayers": raster_layers,
        "controlLayers": [],
        "inpaintMasks": [],
        "regionalGuidance": [],
        "bbox": {
            "rect": {"x": 0, "y": 0, "width": width, "height": height},
            "aspectRatio": {
                "id": ratio_id,
                "value": width / height,
                "isLocked": ratio_id != "Free",
            },
            "scaledSize": {"width": width, "height": height},
            "scaleMethod": "none",
            "modelBase": "sd-1",
        },
        "selectedEntityIdentifier": selected,
        "bookmarkedEntityIdentifier": None,
    }
    return state, embedded_images


def write_invk_project(
    output_path: str | Path,
    *,
    project_name: str,
    width: int,
    height: int,
    layers: Iterable[LayerAsset],
) -> Path:
    path = Path(output_path)
    layer_list = list(layers)
    if not layer_list:
        raise ValueError("Canvas project requires at least one layer")
    if width < 1 or height < 1:
        raise ValueError("Project dimensions must be positive")
    if not project_name.strip():
        raise ValueError("Project name must not be empty")

    state, embedded_images = _build_canvas_state(layer_list, width, height)
    manifest = {
        "version": CANVAS_PROJECT_VERSION,
        "appVersion": INVOKEAI_APP_VERSION,
        "createdAt": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "name": project_name,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, mode="w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("manifest.json", _json_bytes(manifest))
        archive.writestr("canvas_state.json", _json_bytes(state))
        archive.writestr("ref_images.json", b"[]")
        archive.writestr("loras.json", b"[]")
        for image_name, image_bytes in embedded_images:
            archive.writestr(f"images/{image_name}", image_bytes)

    validate_invk_project(path)
    return path


def validate_invk_project(path: str | Path) -> InvkValidationReport:
    project_path = Path(path)
    with ZipFile(project_path) as archive:
        names = set(archive.namelist())
        required = {"manifest.json", "canvas_state.json", "ref_images.json", "loras.json"}
        missing = required - names
        if missing:
            raise ValueError(f"Canvas project is missing files: {', '.join(sorted(missing))}")

        manifest = json.loads(archive.read("manifest.json"))
        if manifest.get("version") != CANVAS_PROJECT_VERSION:
            raise ValueError(f"Unsupported Canvas project version: {manifest.get('version')!r}")
        if not isinstance(manifest.get("name"), str) or not manifest["name"].strip():
            raise ValueError("Canvas project manifest has no name")

        state = json.loads(archive.read("canvas_state.json"))
        bbox = state.get("bbox", {}).get("rect", {})
        width = bbox.get("width")
        height = bbox.get("height")
        if not isinstance(width, int) or not isinstance(height, int) or width < 1 or height < 1:
            raise ValueError("Canvas project has invalid dimensions")

        raster_layers = state.get("rasterLayers")
        if not isinstance(raster_layers, list) or not raster_layers:
            raise ValueError("Canvas project has no raster layers")

        image_names: list[str] = []
        for layer in raster_layers:
            if layer.get("type") != "raster_layer":
                raise ValueError("Canvas project contains an invalid raster layer")
            objects = layer.get("objects")
            if not isinstance(objects, list) or len(objects) != 1 or objects[0].get("type") != "image":
                raise ValueError(f"Layer {layer.get('name')!r} must contain one image object")
            image_name = objects[0].get("image", {}).get("image_name")
            if not isinstance(image_name, str) or f"images/{image_name}" not in names:
                raise ValueError(f"Layer {layer.get('name')!r} references a missing image")
            with archive.open(f"images/{image_name}") as image_file:
                with Image.open(image_file) as image:
                    if image.size != (width, height):
                        raise ValueError(
                            f"Embedded image {image_name!r} size {image.size} does not match {(width, height)}"
                        )
                    image.verify()
            image_names.append(image_name)

    return InvkValidationReport(
        path=project_path,
        project_name=manifest["name"],
        width=width,
        height=height,
        layer_count=len(raster_layers),
        image_names=tuple(image_names),
    )
