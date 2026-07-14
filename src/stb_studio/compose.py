from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps

from stb_studio.constants import (
    WB_CANVAS_SIZE,
    WB_MAX_PRODUCT_HEIGHT_RATIO,
    WB_MAX_PRODUCT_WIDTH_RATIO,
)
from stb_studio.invk import LayerAsset
from stb_studio.strategies import CardStrategy


DEFAULT_FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
)


@dataclass(frozen=True)
class CardBrief:
    product_name: str
    headline: str
    supporting_text: str
    badge: str


@dataclass(frozen=True)
class ComposedVariant:
    strategy: CardStrategy
    layers: tuple[LayerAsset, ...]
    preview: Image.Image
    product_height_ratio: float


def _load_font(size: int, font_path: str | None = None) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (font_path,) if font_path else DEFAULT_FONT_PATHS
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return ImageFont.truetype(candidate, size=max(8, size))
    return ImageFont.load_default(size=max(8, size))


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _fit_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    *,
    max_width: int,
    max_lines: int,
    initial_size: int,
    font_path: str | None,
) -> tuple[ImageFont.ImageFont, list[str]]:
    for size in range(initial_size, 9, -2):
        font = _load_font(size, font_path)
        lines = _wrap_text(draw, text, font, max_width)
        if len(lines) <= max_lines and all(draw.textbbox((0, 0), line, font=font)[2] <= max_width for line in lines):
            return font, lines
    font = _load_font(10, font_path)
    return font, _wrap_text(draw, text, font, max_width)[:max_lines]


def _render_background(background: Image.Image, size: tuple[int, int], strategy: CardStrategy) -> Image.Image:
    canvas = ImageOps.fit(background.convert("RGB"), size, method=Image.Resampling.LANCZOS).convert("RGBA")
    tint = Image.new("RGBA", size, ImageColor.getrgb(strategy.palette[0]) + (30,))
    return Image.alpha_composite(canvas, tint)


def _render_product(subject: Image.Image, size: tuple[int, int], strategy: CardStrategy) -> Image.Image:
    width, height = size
    source = subject.convert("RGBA")
    bbox = source.getchannel("A").getbbox()
    if bbox is None:
        raise ValueError("Reference cutout has an empty alpha channel")
    source = source.crop(bbox)
    requested_width = max(1, int(width * strategy.product_scale))
    minimum_height = max(1, math.ceil(height * strategy.product_min_height))
    maximum_width = max(1, int(width * WB_MAX_PRODUCT_WIDTH_RATIO))
    maximum_height = max(1, int(height * WB_MAX_PRODUCT_HEIGHT_RATIO))

    target_height = max(minimum_height, math.ceil(source.height * requested_width / source.width))
    target_height = min(target_height, maximum_height)
    target_width = math.ceil(source.width * target_height / source.height)
    if target_width > maximum_width:
        target_width = maximum_width
        target_height = math.floor(source.height * target_width / source.width)
    if target_height < minimum_height:
        raise ValueError(
            "Reference cutout is too wide to occupy the required "
            f"{strategy.product_min_height:.0%} of canvas height without clipping"
        )
    source = source.resize((target_width, target_height), Image.Resampling.LANCZOS)

    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    x = int((width - source.width) / 2 + width * strategy.product_offset_x)
    y = int(height - source.height - height * strategy.product_offset_y)
    x = max(0, min(width - source.width, x))
    y = max(int(height * 0.20), min(height - source.height, y))
    layer.alpha_composite(source, (x, y))
    return layer


def alpha_height_ratio(image: Image.Image) -> float:
    bbox = image.convert("RGBA").getchannel("A").getbbox()
    if bbox is None or image.height < 1:
        return 0.0
    return (bbox[3] - bbox[1]) / image.height


def _render_text_layer(
    text: str,
    *,
    size: tuple[int, int],
    color: str,
    align: Literal["left", "center"],
    top: float,
    initial_size: float,
    max_width: float,
    max_lines: int,
    font_path: str | None,
) -> Image.Image:
    width, height = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    font, lines = _fit_text(
        draw,
        text,
        max_width=int(width * max_width),
        max_lines=max_lines,
        initial_size=int(width * initial_size),
        font_path=font_path,
    )
    line_gap = max(2, int(width * 0.012))
    line_heights = [draw.textbbox((0, 0), line, font=font)[3] for line in lines]
    y = int(height * top)
    for line, line_height in zip(lines, line_heights, strict=True):
        text_width = draw.textbbox((0, 0), line, font=font)[2]
        x = int(width * 0.07) if align == "left" else int((width - text_width) / 2)
        shadow = max(1, int(width * 0.003))
        draw.text((x + shadow, y + shadow), line, font=font, fill=(0, 0, 0, 80))
        draw.text((x, y), line, font=font, fill=ImageColor.getrgb(color) + (255,))
        y += line_height + line_gap
    return layer


def _render_accent(
    badge: str,
    *,
    size: tuple[int, int],
    strategy: CardStrategy,
    font_path: str | None,
) -> Image.Image:
    width, height = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    accent = ImageColor.getrgb(strategy.palette[1])
    secondary = ImageColor.getrgb(strategy.palette[2])
    line_width = max(2, int(width * 0.012))
    draw.line(
        [(int(width * 0.07), int(height * 0.055)), (int(width * 0.30), int(height * 0.055))],
        fill=accent + (255,),
        width=line_width,
    )

    font = _load_font(max(10, int(width * 0.036)), font_path)
    text_bbox = draw.textbbox((0, 0), badge, font=font)
    padding_x = int(width * 0.025)
    padding_y = int(height * 0.008)
    badge_width = text_bbox[2] + padding_x * 2
    badge_height = text_bbox[3] + padding_y * 2
    x = width - badge_width - int(width * 0.06)
    y = int(height * 0.055)
    draw.rounded_rectangle(
        (x, y, x + badge_width, y + badge_height),
        radius=max(4, int(width * 0.018)),
        fill=accent + (245,),
    )
    draw.text((x + padding_x, y + padding_y), badge, font=font, fill=secondary + (255,))

    radius = int(width * 0.08)
    draw.ellipse(
        (
            int(width * 0.82) - radius,
            int(height * 0.80) - radius,
            int(width * 0.82) + radius,
            int(height * 0.80) + radius,
        ),
        outline=accent + (150,),
        width=max(2, int(width * 0.008)),
    )
    return layer


def compose_variant(
    subject: Image.Image,
    background: Image.Image,
    *,
    strategy: CardStrategy,
    brief: CardBrief,
    canvas_size: tuple[int, int] = WB_CANVAS_SIZE,
    font_path: str | None = None,
) -> ComposedVariant:
    background_layer = _render_background(background, canvas_size, strategy)
    product_layer = _render_product(subject, canvas_size, strategy)
    product_height_ratio = alpha_height_ratio(product_layer)
    if product_height_ratio < strategy.product_min_height:
        raise ValueError(
            f"Product occupies {product_height_ratio:.1%} of canvas height; "
            f"minimum is {strategy.product_min_height:.0%}"
        )
    headline_layer = _render_text_layer(
        brief.headline,
        size=canvas_size,
        color=strategy.text_color,
        align=strategy.headline_align,
        top=0.10,
        initial_size=0.075,
        max_width=0.86,
        max_lines=2,
        font_path=font_path,
    )
    supporting_layer = _render_text_layer(
        brief.supporting_text,
        size=canvas_size,
        color=strategy.text_color,
        align=strategy.headline_align,
        top=0.245,
        initial_size=0.032,
        max_width=0.72,
        max_lines=2,
        font_path=font_path,
    )
    accent_layer = _render_accent(brief.badge, size=canvas_size, strategy=strategy, font_path=font_path)

    layers = (
        LayerAsset("Background", background_layer, is_locked=True),
        LayerAsset("Product", product_layer),
        LayerAsset("Headline", headline_layer),
        LayerAsset("Supporting Text", supporting_layer),
        LayerAsset("Accent", accent_layer),
    )
    preview = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    for layer in layers:
        if layer.is_enabled:
            preview = Image.alpha_composite(preview, layer.image)
    return ComposedVariant(
        strategy=strategy,
        layers=layers,
        preview=preview,
        product_height_ratio=product_height_ratio,
    )
