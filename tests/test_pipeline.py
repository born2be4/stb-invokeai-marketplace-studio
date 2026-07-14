import tempfile
import unittest
from pathlib import Path

from PIL import Image

from stb_studio.compose import CardBrief
from stb_studio.pipeline import build_job, validate_job_manifest
from stb_studio.provider import OfflineBackgroundProvider


class CountingOfflineProvider(OfflineBackgroundProvider):
    def __init__(self) -> None:
        self.calls = 0

    def generate_background(self, *args, **kwargs):
        self.calls += 1
        return super().generate_background(*args, **kwargs)


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.brief = CardBrief(
            product_name="Test Product",
            headline="СВОБОДА ДВИЖЕНИЯ",
            supporting_text="Продумано до деталей",
            badge="НОВИНКА",
        )

    def _write_reference(self, path: Path) -> None:
        image = Image.new("RGBA", (180, 260), (0, 0, 0, 0))
        image.paste((235, 92, 58, 255), (30, 12, 150, 252))
        image.save(path)

    def test_build_job_creates_baseline_and_four_layered_projects(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            reference = root / "reference.png"
            output = root / "job"
            self._write_reference(reference)
            provider = CountingOfflineProvider()

            result = build_job(
                reference,
                output_dir=output,
                brief=self.brief,
                provider=provider,
                canvas_size=(320, 480),
                background_size=(128, 128),
            )

            self.assertEqual([variant.code for variant in result.variants], ["A", "B", "C", "D", "E"])
            self.assertEqual(provider.calls, 4)
            self.assertEqual(len(list(output.rglob("*.invk"))), 4)
            self.assertTrue((output / "contact-sheet.png").exists())
            manifest = validate_job_manifest(output / "job.json")
            self.assertEqual(manifest.variant_count, 5)
            self.assertEqual(manifest.layered_variant_count, 4)

            for code in ("B", "C", "D", "E"):
                variant_dir = next(output.glob(f"{code}-*"))
                self.assertEqual(len(list((variant_dir / "layers").glob("*.png"))), 5)
                self.assertTrue((variant_dir / "preview.png").exists())
                self.assertTrue((variant_dir / "prompt.txt").exists())

    def test_completed_variants_are_reused(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            reference = root / "reference.png"
            output = root / "job"
            self._write_reference(reference)
            provider = CountingOfflineProvider()

            build_job(
                reference,
                output_dir=output,
                brief=self.brief,
                provider=provider,
                canvas_size=(320, 480),
                background_size=(128, 128),
            )
            build_job(
                reference,
                output_dir=output,
                brief=self.brief,
                provider=provider,
                canvas_size=(320, 480),
                background_size=(128, 128),
            )

            self.assertEqual(provider.calls, 4)

    def test_small_product_is_recomposed_without_regenerating_background(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            reference = root / "reference.png"
            output = root / "job"
            self._write_reference(reference)
            provider = CountingOfflineProvider()

            build_job(
                reference,
                output_dir=output,
                brief=self.brief,
                provider=provider,
                canvas_size=(320, 480),
                background_size=(128, 128),
            )
            product_path = output / "B-lifestyle" / "layers" / "02-product.png"
            tiny_product = Image.new("RGBA", (320, 480), (0, 0, 0, 0))
            tiny_product.paste((220, 70, 45, 255), (140, 300, 180, 340))
            tiny_product.save(product_path)

            build_job(
                reference,
                output_dir=output,
                brief=self.brief,
                provider=provider,
                canvas_size=(320, 480),
                background_size=(128, 128),
            )

            self.assertEqual(provider.calls, 4)
            with Image.open(product_path) as repaired_product:
                bbox = repaired_product.getchannel("A").getbbox()
            self.assertIsNotNone(bbox)
            assert bbox is not None
            self.assertGreaterEqual((bbox[3] - bbox[1]) / 480, 0.50)


if __name__ == "__main__":
    unittest.main()
