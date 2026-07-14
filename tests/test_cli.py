import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from PIL import Image

from stb_studio.cli import build_parser, main
from stb_studio.invk import LayerAsset, write_invk_project


class CliTests(unittest.TestCase):
    def test_build_command_accepts_one_reference_and_offline_mode(self) -> None:
        args = build_parser().parse_args(
            [
                "build",
                "--reference",
                "reference.png",
                "--output",
                "output",
                "--title",
                "Headline",
                "--offline",
            ]
        )

        self.assertEqual(args.command, "build")
        self.assertTrue(args.offline)
        self.assertEqual(args.reference, Path("reference.png"))
        self.assertEqual((args.canvas_width, args.canvas_height), (1200, 1600))

    def test_validate_invk_prints_machine_readable_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "test.invk"
            write_invk_project(
                project,
                project_name="Test",
                width=64,
                height=96,
                layers=[LayerAsset("Background", Image.new("RGBA", (64, 96), "white"))],
            )
            output = io.StringIO()
            with redirect_stdout(output):
                exit_code = main(["validate-invk", str(project)])

        self.assertEqual(exit_code, 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["layer_count"], 1)
        self.assertEqual(report["width"], 64)
        self.assertEqual(report["height"], 96)


if __name__ == "__main__":
    unittest.main()
