import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from PIL import Image

from stb_studio.canvas_install import install_invk_to_canvas
from stb_studio.invk import LayerAsset, write_invk_project


class FakeResponse:
    def __init__(self, payload: object, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self.text = json.dumps(payload)

    def json(self) -> object:
        return self._payload

    def raise_for_status(self) -> None:
        if not self.ok:
            raise RuntimeError(f"HTTP {self.status_code}")


class CanvasInstallTests(unittest.TestCase):
    def test_uploads_layers_and_sets_persisted_canvas_state(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            project = root / "card.invk"
            backup = root / "canvas-backup.json"
            write_invk_project(
                project,
                project_name="Card B",
                width=64,
                height=96,
                layers=[
                    LayerAsset("Background", Image.new("RGBA", (64, 96), "white")),
                    LayerAsset("Product", Image.new("RGBA", (64, 96), (255, 0, 0, 100))),
                ],
            )
            session = Mock()
            session.get.return_value = FakeResponse('{"old":"state"}')
            session.post.side_effect = [
                FakeResponse({"image_name": "uploaded-background.png", "width": 64, "height": 96}, 201),
                FakeResponse({"image_name": "uploaded-product.png", "width": 64, "height": 96}, 201),
                FakeResponse("ok"),
            ]

            report = install_invk_to_canvas(
                project,
                base_url="http://127.0.0.1:9090",
                session=session,
                backup_path=backup,
            )

            self.assertEqual(report.layer_count, 2)
            self.assertTrue(backup.exists())
            self.assertEqual(json.loads(backup.read_text(encoding="utf-8")), {"old": "state"})
            set_call = session.post.call_args_list[-1]
            persisted = json.loads(set_call.kwargs["json"])
            self.assertEqual(persisted["_version"], 3)
            self.assertEqual(
                [layer["name"] for layer in persisted["rasterLayers"]["entities"]],
                ["Background", "Product"],
            )
            self.assertEqual(
                [
                    layer["objects"][0]["image"]["image_name"]
                    for layer in persisted["rasterLayers"]["entities"]
                ],
                ["uploaded-background.png", "uploaded-product.png"],
            )


if __name__ == "__main__":
    unittest.main()
