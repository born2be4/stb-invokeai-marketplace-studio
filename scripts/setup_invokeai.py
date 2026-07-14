#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from stb_studio.invokeai_setup import (  # noqa: E402
    build_model_install_payload,
    load_model_catalog,
    patch_invokeai_tree,
)


def _invokeai_package_root() -> Path:
    spec = importlib.util.find_spec("invokeai")
    if spec is None or not spec.submodule_search_locations:
        raise RuntimeError("InvokeAI is not installed in this Python environment")
    return Path(next(iter(spec.submodule_search_locations)))


def _sync_models(base_url: str, catalog_path: Path) -> dict[str, Any]:
    models = load_model_catalog(catalog_path)
    server = base_url.rstrip("/")
    results: list[dict[str, Any]] = []
    for model in models:
        source = f"external://openai/{model['provider_model_id']}"
        response = requests.post(
            f"{server}/api/v2/models/install?source={quote(source, safe='')}",
            json=build_model_install_payload(model),
            timeout=60,
        )
        if response.status_code in {200, 201, 409}:
            results.append(
                {
                    "provider_model_id": model["provider_model_id"],
                    "status": response.status_code,
                    "ok": True,
                }
            )
            continue
        raise RuntimeError(
            f"Failed to install {model['provider_model_id']}: HTTP {response.status_code}: {response.text[:300]}"
        )
    return {"models": results}


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare InvokeAI 6.13.6 for STB Marketplace Studio")
    subparsers = parser.add_subparsers(dest="command", required=True)
    patch = subparsers.add_parser("patch")
    patch.add_argument("--package-root", type=Path)
    catalog = subparsers.add_parser("catalog")
    catalog.add_argument("--catalog", type=Path, default=REPO_ROOT / "config/models.yaml")
    sync = subparsers.add_parser("sync-models")
    sync.add_argument("--catalog", type=Path, default=REPO_ROOT / "config/models.yaml")
    sync.add_argument("--base-url", default="http://127.0.0.1:9090")
    args = parser.parse_args()

    if args.command == "patch":
        report = patch_invokeai_tree(args.package_root or _invokeai_package_root())
        value: Any = {
            "package_root": str(report.root),
            "changed_files": report.changed_files,
            "files": [str(path) for path in report.files],
        }
    elif args.command == "catalog":
        value = {"models": load_model_catalog(args.catalog)}
    elif args.command == "sync-models":
        value = _sync_models(args.base_url, args.catalog)
    else:
        raise ValueError(args.command)
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
