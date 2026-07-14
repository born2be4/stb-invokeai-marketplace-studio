from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zipfile import ZipFile

import requests

from stb_studio.invk import validate_invk_project


@dataclass(frozen=True)
class CanvasInstallReport:
    project_path: Path
    project_name: str
    layer_count: int
    width: int
    height: int
    uploaded_image_names: tuple[str, ...]
    backup_path: Path | None


def _response_json(response: Any) -> Any:
    if hasattr(response, "raise_for_status"):
        response.raise_for_status()
    elif not response.ok:
        raise RuntimeError(f"InvokeAI returned HTTP {response.status_code}: {response.text[:300]}")
    return response.json()


def _decode_client_state(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def install_invk_to_canvas(
    project_path: str | Path,
    *,
    base_url: str = "http://127.0.0.1:9090",
    session: requests.Session | Any | None = None,
    backup_path: str | Path | None = None,
) -> CanvasInstallReport:
    project = Path(project_path)
    validation = validate_invk_project(project)
    client = session or requests.Session()
    root = base_url.rstrip("/")
    client_state_url = f"{root}/api/v1/client_state/default"

    backup: Path | None = Path(backup_path) if backup_path else None
    if backup is not None:
        response = client.get(
            f"{client_state_url}/get_by_key",
            params={"key": "canvas"},
            timeout=30,
        )
        current_state = _decode_client_state(_response_json(response))
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_text(json.dumps(current_state, ensure_ascii=False, indent=2), encoding="utf-8")

    with ZipFile(project) as archive:
        project_state = json.loads(archive.read("canvas_state.json"))
        raster_layers = copy.deepcopy(project_state["rasterLayers"])
        uploaded_names: list[str] = []

        for layer in raster_layers:
            for object_state in layer.get("objects", []):
                if object_state.get("type") != "image":
                    continue
                original_name = object_state["image"]["image_name"]
                image_bytes = archive.read(f"images/{original_name}")
                response = client.post(
                    f"{root}/api/v1/images/upload",
                    params={
                        "image_category": "user",
                        "is_intermediate": "false",
                        "crop_visible": "false",
                    },
                    files={"file": (original_name, image_bytes, "image/png")},
                    timeout=120,
                )
                uploaded = _response_json(response)
                new_name = uploaded["image_name"]
                object_state["image"]["image_name"] = new_name
                object_state["image"]["width"] = int(uploaded.get("width", validation.width))
                object_state["image"]["height"] = int(uploaded.get("height", validation.height))
                uploaded_names.append(new_name)

    persisted_state = {
        "_version": 3,
        "selectedEntityIdentifier": project_state.get("selectedEntityIdentifier"),
        "bookmarkedEntityIdentifier": project_state.get("bookmarkedEntityIdentifier"),
        "inpaintMasks": {"isHidden": False, "entities": project_state.get("inpaintMasks", [])},
        "rasterLayers": {"isHidden": False, "entities": raster_layers},
        "controlLayers": {"isHidden": False, "entities": project_state.get("controlLayers", [])},
        "regionalGuidance": {"isHidden": False, "entities": project_state.get("regionalGuidance", [])},
        "bbox": project_state["bbox"],
    }
    response = client.post(
        f"{client_state_url}/set_by_key",
        params={"key": "canvas"},
        json=json.dumps(persisted_state, ensure_ascii=False, separators=(",", ":")),
        timeout=30,
    )
    _response_json(response)
    return CanvasInstallReport(
        project_path=project,
        project_name=validation.project_name,
        layer_count=validation.layer_count,
        width=validation.width,
        height=validation.height,
        uploaded_image_names=tuple(uploaded_names),
        backup_path=backup,
    )
