#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from stb_studio.compose import CardBrief  # noqa: E402
from stb_studio.canvas_install import install_invk_to_canvas  # noqa: E402
from stb_studio.config import load_invokeai_provider_config  # noqa: E402
from stb_studio.invk import validate_invk_project  # noqa: E402
from stb_studio.pipeline import build_job, validate_job_manifest  # noqa: E402
from stb_studio.provider import ImageProvider, OfflineBackgroundProvider  # noqa: E402


SERVER_INFO = {"name": "stb-invokeai-marketplace-studio", "version": "0.2.0"}
DEFAULT_INVOKEAI_ROOT = "/home/codex/workspace/invokeai"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "stb_build_layered_cards",
        "description": "Build baseline A and four editable five-layer InvokeAI projects B-E from one reference image.",
        "inputSchema": {
            "type": "object",
            "required": ["reference", "output", "title"],
            "properties": {
                "reference": {"type": "string"},
                "output": {"type": "string"},
                "title": {"type": "string"},
                "subtitle": {"type": "string"},
                "badge": {"type": "string"},
                "product_name": {"type": "string"},
                "offline": {"type": "boolean"},
                "force": {"type": "boolean"},
                "model": {"type": "string"},
                "invokeai_root": {"type": "string"},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "stb_validate_invk",
        "description": "Validate an InvokeAI .invk project and report its canvas size and raster layers.",
        "inputSchema": {
            "type": "object",
            "required": ["project"],
            "properties": {"project": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "stb_validate_job",
        "description": "Validate an STB A-E job manifest without generating images.",
        "inputSchema": {
            "type": "object",
            "required": ["manifest"],
            "properties": {"manifest": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "stb_list_outputs",
        "description": "List previews and layered .invk files in a completed STB job directory.",
        "inputSchema": {
            "type": "object",
            "required": ["output"],
            "properties": {"output": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "stb_install_canvas",
        "description": "Back up the current local Canvas and install a layered .invk project for immediate editing.",
        "inputSchema": {
            "type": "object",
            "required": ["project"],
            "properties": {
                "project": {"type": "string"},
                "base_url": {"type": "string"},
                "backup": {"type": "string"},
            },
            "additionalProperties": False,
        },
    },
]


def _validation_dict(project: str | Path) -> dict[str, Any]:
    report = validate_invk_project(project)
    return {
        "status": "ok",
        "path": str(report.path),
        "project_name": report.project_name,
        "width": report.width,
        "height": report.height,
        "layer_count": report.layer_count,
        "image_names": list(report.image_names),
    }


def _list_outputs(output: str | Path) -> dict[str, Any]:
    root = Path(output)
    manifest = root / "job.json"
    report = validate_job_manifest(manifest)
    projects = [_validation_dict(path) for path in sorted(root.rglob("*.invk"))]
    previews = [str(path) for path in sorted(root.glob("*/preview.png"))]
    return {
        "status": "ok",
        "output": str(root),
        "variant_count": report.variant_count,
        "layered_variant_count": report.layered_variant_count,
        "projects": projects,
        "previews": previews,
        "contact_sheet": str(root / "contact-sheet.png"),
    }


def call_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "stb_validate_invk":
        return _validation_dict(args["project"])
    if name == "stb_validate_job":
        report = validate_job_manifest(args["manifest"])
        return {
            "status": "ok",
            "path": str(report.path),
            "variant_count": report.variant_count,
            "layered_variant_count": report.layered_variant_count,
            "width": report.canvas_width,
            "height": report.canvas_height,
        }
    if name == "stb_list_outputs":
        return _list_outputs(args["output"])
    if name == "stb_install_canvas":
        report = install_invk_to_canvas(
            args["project"],
            base_url=args.get("base_url") or "http://127.0.0.1:9090",
            backup_path=args.get("backup"),
        )
        return {
            "status": "ok",
            "project": str(report.project_path),
            "project_name": report.project_name,
            "width": report.width,
            "height": report.height,
            "layer_count": report.layer_count,
            "uploaded_image_names": list(report.uploaded_image_names),
            "backup": str(report.backup_path) if report.backup_path else None,
        }
    if name == "stb_build_layered_cards":
        reference = Path(args["reference"])
        if args.get("offline"):
            provider = OfflineBackgroundProvider()
        else:
            config = load_invokeai_provider_config(
                args.get("invokeai_root") or DEFAULT_INVOKEAI_ROOT,
                model=args.get("model") or "openai/gpt-image-2",
            )
            provider = ImageProvider(config)
        result = build_job(
            reference,
            output_dir=args["output"],
            brief=CardBrief(
                product_name=args.get("product_name") or reference.stem,
                headline=args["title"],
                supporting_text=args.get("subtitle") or "Продумано до деталей",
                badge=args.get("badge") or "НОВИНКА",
            ),
            provider=provider,
            force=bool(args.get("force")),
        )
        return _list_outputs(result.output_dir)
    raise ValueError(f"Unknown tool: {name}")


def _text_result(data: Any) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}]}


def handle(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    message_id = message.get("id")
    try:
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "result": {
                    "protocolVersion": message.get("params", {}).get("protocolVersion", "2024-11-05"),
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": SERVER_INFO,
                },
            }
        if method == "notifications/initialized":
            return None
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": message_id, "result": {"tools": TOOLS}}
        if method == "tools/call":
            params = message.get("params", {})
            result = call_tool(params.get("name"), params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": message_id, "result": _text_result(result)}
        if message_id is not None:
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        return None
    except Exception as error:
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "error": {
                "code": -32000,
                "message": str(error),
                "data": {"type": type(error).__name__, "traceback": traceback.format_exc(limit=6)},
            },
        }


def main() -> int:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            response = handle(json.loads(line))
        except Exception as error:
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(error)}}
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
