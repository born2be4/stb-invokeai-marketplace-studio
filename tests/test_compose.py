import unittest

from PIL import Image

from stb_studio.compose import CardBrief, compose_variant
from stb_studio.strategies import STRATEGIES


class ComposeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.canvas_size = (320, 480)
        self.subject = Image.new("RGBA", (120, 220), (0, 0, 0, 0))
        self.subject.paste((230, 80, 60, 255), (20, 10, 100, 215))
        self.background = Image.new("RGB", (256, 256), (24, 54, 72))
        self.brief = CardBrief(
            product_name="Лёгкий образ",
            headline="СВОБОДА ДВИЖЕНИЯ",
            supporting_text="Продумано до деталей",
            badge="НОВИНКА",
        )

    def test_compose_variant_returns_five_full_size_rgba_layers(self) -> None:
        result = compose_variant(
            self.subject,
            self.background,
            strategy=STRATEGIES[0],
            brief=self.brief,
            canvas_size=self.canvas_size,
        )

        self.assertEqual(
            [layer.name for layer in result.layers],
            ["Background", "Product", "Headline", "Supporting Text", "Accent"],
        )
        self.assertTrue(all(layer.image.mode == "RGBA" for layer in result.layers))
        self.assertTrue(all(layer.image.size == self.canvas_size for layer in result.layers))
        self.assertEqual(result.preview.mode, "RGBA")
        self.assertEqual(result.preview.size, self.canvas_size)

    def test_product_and_typography_layers_are_non_empty(self) -> None:
        result = compose_variant(
            self.subject,
            self.background,
            strategy=STRATEGIES[1],
            brief=self.brief,
            canvas_size=self.canvas_size,
        )

        for index in (1, 2, 3, 4):
            self.assertIsNotNone(result.layers[index].image.getchannel("A").getbbox())

    def test_product_occupies_at_least_half_of_canvas_height(self) -> None:
        wide_subject = Image.new("RGBA", (500, 400), (220, 70, 45, 255))
        result = compose_variant(
            wide_subject,
            self.background,
            strategy=STRATEGIES[0],
            brief=self.brief,
            canvas_size=self.canvas_size,
        )

        product_bbox = result.layers[1].image.getchannel("A").getbbox()
        self.assertIsNotNone(product_bbox)
        assert product_bbox is not None
        product_height_ratio = (product_bbox[3] - product_bbox[1]) / self.canvas_size[1]
        self.assertGreaterEqual(product_height_ratio, 0.50)

    def test_four_distinct_marketplace_strategies_are_defined(self) -> None:
        self.assertEqual([strategy.code for strategy in STRATEGIES], ["B", "C", "D", "E"])
        self.assertEqual(len({strategy.background_prompt for strategy in STRATEGIES}), 4)
        for strategy in STRATEGIES:
            self.assertIn("no product", strategy.background_prompt.lower())
            self.assertIn("no text", strategy.background_prompt.lower())


if __name__ == "__main__":
    unittest.main()
