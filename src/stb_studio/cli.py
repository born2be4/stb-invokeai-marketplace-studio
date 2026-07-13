from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from stb_studio.canvas_install import install_invk_to_canvas
from stb_studio.compose import CardBrief
from stb_studio.config import load_config, load_invokeai_provider_config
from stb_studio.constants import WB_CANVAS_SIZE
from stb_studio.invk import validate_invk_project
from stb_studio.pipeline import build_job, validate_job_manifest
from stb_studio.provider import ImageProvider, OfflineBackgroundProvider


DEFAULT_INVOKEAI_ROOT = Path("/home/codex/workspace/invokeai")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stb-studio",
        description="Build editable InvokeAI marketplace card projects from one reference image.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="Build baseline A and layered variants B-E")
    build.add_argument("--reference", type=Path, required=True, help="Source product image")
    build.add_argument("--output", type=Path, required=True, help="Output job directory")
    build.add_argument("--title", required=True, help="Main marketing headline")
    build.add_argument("--subtitle", default="Продумано до деталей", help="Supporting copy")
    build.add_argument("--badge", default="НОВИНКА", help="Short badge text")
    build.add_argument("--product-name", default=None, help="Product or SKU name")
    build.add_argument("--offline", action="store_true", help="Use deterministic local backgrounds")
    build.add_argument("--force", action="store_true", help="Regenerate completed variants")
    build.add_argument("--config", type=Path, help="STB YAML configuration")
    build.add_argument("--invokeai-root", type=Path, default=DEFAULT_INVOKEAI_ROOT)
    build.add_argument("--model", default="openai/gpt-image-2")
    build.add_argument("--canvas-width", type=int, default=WB_CANVAS_SIZE[0])
    build.add_argument("--canvas-height", type=int, default=WB_CANVAS_SIZE[1])
    build.add_argument("--background-size", type=int, default=1024)
    build.add_argument("--font-path", default=None)

    validate_invk = subparsers.add_parser("validate-invk", help="Validate one InvokeAI Canvas project")
    validate_invk.add_argument("project", type=Path)

    validate_job = subparsers.add_parser("validate-job", help="Validate an STB job manifest")
    validate_job.add_argument("manifest", type=Path)

    install_canvas = subparsers.add_parser("install-canvas", help="Install a layered .invk project into local Canvas")
    install_canvas.add_argument("project", type=Path)
    install_canvas.add_argument("--base-url", default="http://127.0.0.1:9090")
    install_canvas.add_argument("--backup", type=Path)
    return parser


def _print_json(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def _run_build(args: argparse.Namespace) -> int:
    if args.offline:
        provider = OfflineBackgroundProvider()
    elif args.config:
        studio_config = load_config(args.config)
        provider = ImageProvider(studio_config.provider)
        if args.font_path is None:
            args.font_path = studio_config.font_path
    else:
        provider_config = load_invokeai_provider_config(args.invokeai_root, model=args.model)
        provider = ImageProvider(provider_config)

    brief = CardBrief(
        product_name=args.product_name or args.reference.stem,
        headline=args.title,
        supporting_text=args.subtitle,
        badge=args.badge,
    )
    result = build_job(
        args.reference,
        output_dir=args.output,
        brief=brief,
        provider=provider,
        canvas_size=(args.canvas_width, args.canvas_height),
        background_size=(args.background_size, args.background_size),
        font_path=args.font_path,
        force=args.force,
    )
    _print_json(
        {
            "status": "ok",
            "output_dir": str(result.output_dir),
            "manifest": str(result.manifest_path),
            "contact_sheet": str(result.contact_sheet_path),
            "variants": [
                {
                    "code": variant.code,
                    "preview": str(variant.preview_path),
                    "project": str(variant.project_path) if variant.project_path else None,
                    "reused": variant.reused,
                }
                for variant in result.variants
            ],
        }
    )
    return 0


def _run_validate_invk(args: argparse.Namespace) -> int:
    report = validate_invk_project(args.project)
    _print_json(
        {
            "status": "ok",
            "path": str(report.path),
            "project_name": report.project_name,
            "width": report.width,
            "height": report.height,
            "layer_count": report.layer_count,
            "image_names": list(report.image_names),
        }
    )
    return 0


def _run_validate_job(args: argparse.Namespace) -> int:
    report = validate_job_manifest(args.manifest)
    _print_json(
        {
            "status": "ok",
            "path": str(report.path),
            "variant_count": report.variant_count,
            "layered_variant_count": report.layered_variant_count,
            "width": report.canvas_width,
            "height": report.canvas_height,
        }
    )
    return 0


def _run_install_canvas(args: argparse.Namespace) -> int:
    report = install_invk_to_canvas(
        args.project,
        base_url=args.base_url,
        backup_path=args.backup,
    )
    _print_json(
        {
            "status": "ok",
            "project": str(report.project_path),
            "project_name": report.project_name,
            "width": report.width,
            "height": report.height,
            "layer_count": report.layer_count,
            "uploaded_image_names": list(report.uploaded_image_names),
            "backup": str(report.backup_path) if report.backup_path else None,
        }
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            return _run_build(args)
        if args.command == "validate-invk":
            return _run_validate_invk(args)
        if args.command == "validate-job":
            return _run_validate_job(args)
        if args.command == "install-canvas":
            return _run_install_canvas(args)
        parser.error(f"Unknown command: {args.command}")
    except Exception as error:
        print(f"stb-studio: {error}", file=sys.stderr)
        return 1
    return 2
