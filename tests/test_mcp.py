import importlib.util
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from stb_studio.invk import LayerAsset, write_invk_project


REPO_ROOT = Path(__file__).resolve().parents[1]
MCP_PATH = REPO_ROOT / "mcp" / "stb_invokeai_mcp.py"
SKILL_PATH = REPO_ROOT / "codex-skill" / "SKILL.md"


def load_mcp_module():
    spec = importlib.util.spec_from_file_location("stb_invokeai_mcp", MCP_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load MCP module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class McpTests(unittest.TestCase):
    def test_mcp_lists_layered_workflow_tools(self) -> None:
        module = load_mcp_module()
        names = {tool["name"] for tool in module.TOOLS}

        self.assertTrue(
            {
                "stb_build_layered_cards",
                "stb_validate_invk",
                "stb_validate_job",
                "stb_list_outputs",
            }.issubset(names)
        )

    def test_mcp_validates_project_through_shared_code(self) -> None:
        module = load_mcp_module()
        with tempfile.TemporaryDirectory() as temp_dir:
            project = Path(temp_dir) / "project.invk"
            write_invk_project(
                project,
                project_name="MCP Test",
                width=64,
                height=96,
                layers=[LayerAsset("Background", Image.new("RGBA", (64, 96), "white"))],
            )

            result = module.call_tool("stb_validate_invk", {"project": str(project)})

        self.assertEqual(result["layer_count"], 1)
        self.assertEqual(result["width"], 64)

    def test_skill_contains_agent_safety_and_layer_rules(self) -> None:
        content = SKILL_PATH.read_text(encoding="utf-8")

        self.assertIn("description: Use when", content)
        self.assertIn("one reference", content.lower())
        self.assertIn("five layers", content.lower())
        self.assertIn("50%", content)
        self.assertIn("3:4", content)
        self.assertIn("never print", content.lower())
        self.assertIn("designer review", content.lower())


if __name__ == "__main__":
    unittest.main()
