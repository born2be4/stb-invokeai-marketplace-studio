import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from stb_studio.invk import LayerAsset, validate_invk_project, write_invk_project


class InvkProjectTests(unittest.TestCase):
    def setUp(self) -> None:
        self.width = 320
        self.height = 480
        self.background = Image.new("RGBA", (self.width, self.height), (20, 30, 40, 255))
        self.product = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
        self.product.paste((220, 40, 70, 255), (80, 90, 240, 430))

    def test_write_project_embeds_named_raster_layers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "card.invk"
            write_invk_project(
                output,
                project_name="Card B",
                width=self.width,
                height=self.height,
                layers=[
                    LayerAsset("Background", self.background),
                    LayerAsset("Product", self.product),
                ],
            )

            with ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertTrue(
                    {
                        "manifest.json",
                        "canvas_state.json",
                        "ref_images.json",
                        "loras.json",
                    }.issubset(names)
                )
                manifest = json.loads(archive.read("manifest.json"))
                self.assertEqual(manifest["version"], 1)
                self.assertEqual(manifest["appVersion"], "6.13.6")
                self.assertEqual(manifest["name"], "Card B")

                state = json.loads(archive.read("canvas_state.json"))
                self.assertEqual(
                    [layer["name"] for layer in state["rasterLayers"]],
                    ["Background", "Product"],
                )
                self.assertTrue(all(layer["id"].startswith("raster_layer:") for layer in state["rasterLayers"]))
                self.assertTrue(all(layer["isTransparencyLocked"] is False for layer in state["rasterLayers"]))
                self.assertTrue(
                    all(layer["objects"][0]["id"].startswith("image:") for layer in state["rasterLayers"])
                )
                self.assertEqual(state["bbox"]["rect"]["width"], self.width)
                self.assertEqual(state["bbox"]["rect"]["height"], self.height)
                self.assertEqual(state["bbox"]["modelBase"], "sd-1")

                image_names = [
                    layer["objects"][0]["image"]["image_name"]
                    for layer in state["rasterLayers"]
                ]
                self.assertEqual(len(set(image_names)), 2)
                self.assertTrue(all(f"images/{name}" in names for name in image_names))

            report = validate_invk_project(output)
            self.assertEqual(report.layer_count, 2)
            self.assertEqual(report.width, self.width)
            self.assertEqual(report.height, self.height)

    def test_rejects_wrong_layer_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "card.invk"
            wrong_size = Image.new("RGBA", (64, 64), (255, 0, 0, 255))

            with self.assertRaisesRegex(ValueError, "must match project size"):
                write_invk_project(
                    output,
                    project_name="Broken",
                    width=self.width,
                    height=self.height,
                    layers=[LayerAsset("Wrong", wrong_size)],
                )

    def test_rejects_empty_project(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(ValueError, "at least one layer"):
                write_invk_project(
                    Path(temp_dir) / "empty.invk",
                    project_name="Empty",
                    width=self.width,
                    height=self.height,
                    layers=[],
                )


if __name__ == "__main__":
    unittest.main()
