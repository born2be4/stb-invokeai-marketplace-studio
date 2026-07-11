from __future__ import annotations

from collections.abc import Callable

from PIL import Image


SubjectRemover = Callable[[Image.Image], Image.Image]


def _has_useful_alpha(image: Image.Image) -> bool:
    if image.mode != "RGBA":
        return False
    minimum, maximum = image.getchannel("A").getextrema()
    return minimum < 255 and maximum > 0


def _default_remover(image: Image.Image) -> Image.Image:
    try:
        from rembg import remove
    except ImportError as error:
        raise RuntimeError(
            "Reference image has no transparency. Install subject extraction with "
            "`pip install -e .[subject]` or pass an RGBA cutout."
        ) from error
    result = remove(image)
    if not isinstance(result, Image.Image):
        raise RuntimeError("Subject extractor returned an unsupported result")
    return result


def extract_subject(image: Image.Image, *, remover: SubjectRemover | None = None) -> Image.Image:
    source = image.convert("RGBA")
    if _has_useful_alpha(source):
        return source

    extracted = (remover or _default_remover)(image).convert("RGBA")
    alpha = extracted.getchannel("A")
    if alpha.getbbox() is None or alpha.getextrema()[1] == 0:
        raise ValueError("Subject extraction produced an empty subject")
    if alpha.getextrema()[0] == 255:
        raise ValueError("Subject extraction did not create transparency")
    return extracted
