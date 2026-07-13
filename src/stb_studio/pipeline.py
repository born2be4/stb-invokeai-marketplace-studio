from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps

from stb_studio.compose import CardBrief, alpha_height_ratio, compose_variant
from stb_studio.constants import WB_CANVAS_SIZE, WB_MIN_PRODUCT_HEIGHT_RATIO
from stb_studio.invk import validate_invk_project, write_invk_project
from stb_studio.provider import BackgroundProvider
from stb_studio.strategies import STRATEGIES, CardStrategy
from stb_studio.subject import extract_subject


JOB_SCHEMA_VERSION = 1


@dataclass(frozen=True)
class VariantResult:
    code: str
    name: str
    directory: Path
    preview_path: Path
    project_path: Path | None
    reused: bool


@dataclass(frozen=True)
class BuildResult:
    output_dir: Path
    manifest_path: Path
    contact_sheet_path: Path
    variants: tuple[VariantResult, ...]


@dataclass(frozen=True)
class JobManifestReport:
    path: Path
    variant_count: int
    layered_variant_count: int
    canvas_width: int
    canvas_height: int


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_preview(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    preview = Image.new("RGBA", size, (242, 243, 240, 255))
    contained = ImageOps.contain(image.convert("RGBA"), size, Image.Resampling.LANCZOS)
    x = (size[0] - contained.width) // 2
    y = (size[1] - contained.height) // 2
    preview.alpha_composite(contained, (x, y))
    return preview


def _layer_file_name(index: int, name: str) -> str:
    slug = "".join(character.lower() if character.isalnum() else "-" for character in name)
    slug = "-".join(part for part in slug.split("-") if part)
    return f"{index:02d}-{slug or 'layer'}.png"


def _project_path(variant_dir: Path, strategy: CardStrategy) -> Path:
    return variant_dir / f"{strategy.code}-{strategy.slug}.invk"


def _variant_is_complete(
    variant_dir: Path,
    strategy: CardStrategy,
    canvas_size: tuple[int, int],
) -> bool:
    project = _project_path(variant_dir, strategy)
    required = [variant_dir / "preview.png", variant_dir / "prompt.txt", variant_dir / "metadata.json", project]
    if not all(path.exists() for path in required):
        return False
    layer_files = list((variant_dir / "layers").glob("*.png"))
    if len(layer_files) != 5:
        return False
    try:
        report = validate_invk_project(project)
        with Image.open(variant_dir / "layers" / _layer_file_name(2, "Product")) as product_layer:
            product_height_ratio = alpha_height_ratio(product_layer)
        return (
            report.layer_count == 5
            and (report.width, report.height) == canvas_size
            and product_height_ratio >= WB_MIN_PRODUCT_HEIGHT_RATIO
        )
    except (OSError, ValueError):
        return False


def _create_variant(
    *,
    output_dir: Path,
    subject: Image.Image,
    strategy: CardStrategy,
    brief: CardBrief,
    provider: BackgroundProvider,
    canvas_size: tuple[int, int],
    background_size: tuple[int, int],
    font_path: str | None,
    reuse_background: bool,
) -> VariantResult:
    variant_dir = output_dir / f"{strategy.code}-{strategy.slug}"
    layers_dir = variant_dir / "layers"
    layers_dir.mkdir(parents=True, exist_ok=True)

    background_path = variant_dir / "background-source.png"
    background_reused = reuse_background and background_path.is_file()
    if background_reused:
        with Image.open(background_path) as background_file:
            background = background_file.convert("RGBA")
    else:
        background = provider.generate_background(
            strategy.background_prompt,
            background_size[0],
            background_size[1],
            strategy=strategy,
        )
        background.save(background_path, format="PNG")
    composed = compose_variant(
        subject,
        background,
        strategy=strategy,
        brief=brief,
        canvas_size=canvas_size,
        font_path=font_path,
    )
    for index, layer in enumerate(composed.layers, start=1):
        layer.image.save(layers_dir / _layer_file_name(index, layer.name), format="PNG", optimize=True)
    preview_path = variant_dir / "preview.png"
    composed.preview.save(preview_path, format="PNG", optimize=True)

    project_path = _project_path(variant_dir, strategy)
    write_invk_project(
        project_path,
        project_name=f"WB {strategy.code} - {strategy.name}",
        width=canvas_size[0],
        height=canvas_size[1],
        layers=composed.layers,
    )
    (variant_dir / "prompt.txt").write_text(strategy.background_prompt + "\n", encoding="utf-8")
    _write_json(
        variant_dir / "metadata.json",
        {
            "code": strategy.code,
            "strategy": strategy.slug,
            "strategy_name": strategy.name,
            "canvas": {"width": canvas_size[0], "height": canvas_size[1]},
            "format": "Wildberries 3:4",
            "product_height_ratio": round(composed.product_height_ratio, 4),
            "background_reused": background_reused,
            "layers": [layer.name for layer in composed.layers],
            "project": project_path.name,
            "prompt_file": "prompt.txt",
        },
    )
    return VariantResult(
        code=strategy.code,
        name=strategy.name,
        directory=variant_dir,
        preview_path=preview_path,
        project_path=project_path,
        reused=False,
    )


def _load_reused_variant(output_dir: Path, strategy: CardStrategy) -> VariantResult:
    variant_dir = output_dir / f"{strategy.code}-{strategy.slug}"
    return VariantResult(
        code=strategy.code,
        name=strategy.name,
        directory=variant_dir,
        preview_path=variant_dir / "preview.png",
        project_path=_project_path(variant_dir, strategy),
        reused=True,
    )


def _contact_sheet(variants: list[VariantResult], output_path: Path) -> None:
    tile_size = (256, 384)
    label_height = 44
    gap = 16
    width = len(variants) * tile_size[0] + (len(variants) - 1) * gap
    height = tile_size[1] + label_height
    sheet = Image.new("RGB", (width, height), (25, 29, 31))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default(size=18)

    for index, variant in enumerate(variants):
        with Image.open(variant.preview_path) as preview:
            tile = ImageOps.fit(preview.convert("RGB"), tile_size, Image.Resampling.LANCZOS)
        x = index * (tile_size[0] + gap)
        sheet.paste(tile, (x, label_height))
        label = f"{variant.code}  {variant.name}"
        draw.text((x + 8, 9), label, font=font, fill=(244, 246, 243))
    sheet.save(output_path, format="PNG", optimize=True)


def build_job(
    reference_path: str | Path,
    *,
    output_dir: str | Path,
    brief: CardBrief,
    provider: BackgroundProvider,
    canvas_size: tuple[int, int] = WB_CANVAS_SIZE,
    background_size: tuple[int, int] = (1024, 1024),
    font_path: str | None = None,
    force: bool = False,
) -> BuildResult:
    reference = Path(reference_path)
    if not reference.is_file():
        raise FileNotFoundError(f"Reference image not found: {reference}")
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    with Image.open(reference) as source_file:
        source = source_file.convert("RGBA")
    subject = extract_subject(source)

    source_copy = output / f"source-reference{reference.suffix.lower() or '.png'}"
    if source_copy.resolve() != reference.resolve():
        shutil.copy2(reference, source_copy)

    baseline_dir = output / "A-baseline"
    baseline_dir.mkdir(parents=True, exist_ok=True)
    baseline_preview = baseline_dir / "preview.png"
    _safe_preview(source, canvas_size).save(baseline_preview, format="PNG", optimize=True)
    baseline_original = baseline_dir / f"original{reference.suffix.lower() or '.png'}"
    if baseline_original.resolve() != reference.resolve():
        shutil.copy2(reference, baseline_original)
    _write_json(
        baseline_dir / "metadata.json",
        {
            "code": "A",
            "strategy": "baseline",
            "source_unchanged": True,
            "original": baseline_original.name,
        },
    )
    variants: list[VariantResult] = [
        VariantResult(
            code="A",
            name="Baseline",
            directory=baseline_dir,
            preview_path=baseline_preview,
            project_path=None,
            reused=baseline_preview.exists(),
        )
    ]

    for strategy in STRATEGIES:
        variant_dir = output / f"{strategy.code}-{strategy.slug}"
        if not force and _variant_is_complete(variant_dir, strategy, canvas_size):
            variants.append(_load_reused_variant(output, strategy))
            continue
        variants.append(
            _create_variant(
                output_dir=output,
                subject=subject,
                strategy=strategy,
                brief=brief,
                provider=provider,
                canvas_size=canvas_size,
                background_size=background_size,
                font_path=font_path,
                reuse_background=not force,
            )
        )

    contact_sheet_path = output / "contact-sheet.png"
    _contact_sheet(variants, contact_sheet_path)
    manifest_path = output / "job.json"
    manifest: dict[str, Any] = {
        "schema_version": JOB_SCHEMA_VERSION,
        "created_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "reference": {
            "file": source_copy.name,
            "sha256": _sha256(reference),
        },
        "canvas": {"width": canvas_size[0], "height": canvas_size[1]},
        "brief": asdict(brief),
        "variant_count": len(variants),
        "layered_variant_count": sum(variant.project_path is not None for variant in variants),
        "variants": [
            {
                "code": variant.code,
                "name": variant.name,
                "directory": variant.directory.name,
                "preview": str(variant.preview_path.relative_to(output)),
                "project": str(variant.project_path.relative_to(output)) if variant.project_path else None,
                "reused": variant.reused,
            }
            for variant in variants
        ],
    }
    _write_json(manifest_path, manifest)
    return BuildResult(
        output_dir=output,
        manifest_path=manifest_path,
        contact_sheet_path=contact_sheet_path,
        variants=tuple(variants),
    )


def validate_job_manifest(path: str | Path) -> JobManifestReport:
    manifest_path = Path(path)
    value = json.loads(manifest_path.read_text(encoding="utf-8"))
    if value.get("schema_version") != JOB_SCHEMA_VERSION:
        raise ValueError(f"Unsupported job schema: {value.get('schema_version')!r}")
    canvas = value.get("canvas", {})
    variants = value.get("variants")
    if not isinstance(variants, list) or len(variants) != value.get("variant_count"):
        raise ValueError("Job manifest has an invalid variant list")
    layered = sum(isinstance(item, dict) and bool(item.get("project")) for item in variants)
    if layered != value.get("layered_variant_count"):
        raise ValueError("Job manifest has an invalid layered variant count")
    return JobManifestReport(
        path=manifest_path,
        variant_count=len(variants),
        layered_variant_count=layered,
        canvas_width=int(canvas["width"]),
        canvas_height=int(canvas["height"]),
    )
