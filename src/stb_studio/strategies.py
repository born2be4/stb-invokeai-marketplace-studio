from __future__ import annotations

from dataclasses import dataclass

from stb_studio.constants import WB_MIN_PRODUCT_HEIGHT_RATIO


@dataclass(frozen=True)
class CardStrategy:
    code: str
    slug: str
    name: str
    background_prompt: str
    palette: tuple[str, str, str]
    text_color: str
    product_scale: float
    product_offset_x: float
    product_offset_y: float
    headline_align: str
    product_min_height: float = WB_MIN_PRODUCT_HEIGHT_RATIO

    def __post_init__(self) -> None:
        if not 0 < self.product_min_height <= 1:
            raise ValueError("Product minimum height ratio must be between 0 and 1")


STRATEGIES: tuple[CardStrategy, ...] = (
    CardStrategy(
        code="B",
        slug="lifestyle",
        name="Lifestyle Scene",
        background_prompt=(
            "Vertical premium marketplace card background, airy natural lifestyle scene, "
            "soft daylight, clean architectural depth, generous central negative space for a cutout product, "
            "sage green and pale sky accents, editorial commercial photography, no product, no person, "
            "no text, no logo, no watermark, no frame, no collage"
        ),
        palette=("#DDE8D3", "#315B4A", "#F5F8F0"),
        text_color="#173A30",
        product_scale=0.72,
        product_offset_x=0.10,
        product_offset_y=0.06,
        headline_align="left",
    ),
    CardStrategy(
        code="C",
        slug="premium-studio",
        name="Premium Studio",
        background_prompt=(
            "Vertical luxury marketplace studio background, sculptural light, pearl white cyclorama, "
            "subtle graphite shadow and restrained metallic accent, clear center stage with negative space, "
            "high-end product advertising, no product, no person, no text, no logo, no watermark, no collage"
        ),
        palette=("#F0F1EE", "#1D2328", "#B8A77A"),
        text_color="#171B1F",
        product_scale=0.76,
        product_offset_x=0.00,
        product_offset_y=0.08,
        headline_align="center",
    ),
    CardStrategy(
        code="D",
        slug="problem-solution",
        name="Problem Solution",
        background_prompt=(
            "Vertical clean marketplace infographic background, crisp white and cool gray studio plane, "
            "subtle geometric zones for benefit callouts, one strong coral accent, spacious central product area, "
            "clear commercial lighting, no product, no person, no text, no logo, no watermark, no collage"
        ),
        palette=("#F7F7F4", "#27343B", "#F05A47"),
        text_color="#18252B",
        product_scale=0.68,
        product_offset_x=-0.10,
        product_offset_y=0.10,
        headline_align="left",
    ),
    CardStrategy(
        code="E",
        slug="seasonal-promo",
        name="Seasonal Promo",
        background_prompt=(
            "Vertical modern seasonal marketplace campaign background, luminous cobalt blue with fresh lime and "
            "white accents, bold paper-like shapes, energetic but uncluttered, central negative space for a cutout "
            "product, premium retail art direction, no product, no person, no text, no logo, no watermark, no collage"
        ),
        palette=("#2355D8", "#D8F238", "#FFFFFF"),
        text_color="#FFFFFF",
        product_scale=0.70,
        product_offset_x=0.08,
        product_offset_y=0.08,
        headline_align="left",
    ),
)


def get_strategy(code: str) -> CardStrategy:
    normalized = code.upper().strip()
    for strategy in STRATEGIES:
        if strategy.code == normalized:
            return strategy
    raise ValueError(f"Unknown strategy code: {code!r}")
