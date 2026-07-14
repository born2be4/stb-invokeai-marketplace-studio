import importlib.util
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO_ROOT / "codex-skill"
PACKAGER_PATH = REPO_ROOT / "scripts" / "package_skill.py"


def load_packager():
    spec = importlib.util.spec_from_file_location("package_skill", PACKAGER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load skill packager")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SkillPackageTests(unittest.TestCase):
    def test_skill_contains_transferable_agent_resources(self) -> None:
        expected = {
            "SKILL.md",
            "agents/openai.yaml",
            "references/api.md",
            "references/mcp.md",
            "references/workflow.md",
        }

        self.assertTrue(expected.issubset({path.relative_to(SKILL_DIR).as_posix() for path in SKILL_DIR.rglob("*") if path.is_file()}))

    def test_skill_covers_api_wb_and_secret_rules(self) -> None:
        content = "\n".join(
            path.read_text(encoding="utf-8")
            for path in sorted(SKILL_DIR.rglob("*.md"))
        ).lower()

        self.assertIn("https://api.provod.ai", content)
        self.assertIn("/v1/models", content)
        self.assertIn("1200x1600", content)
        self.assertIn("50%", content)
        self.assertIn("stb_build_layered_cards", content)
        self.assertIn("never print", content)
        self.assertIn("private/api_keys.yaml", content)

    def test_public_skill_tree_contains_no_secret_values(self) -> None:
        packager = load_packager()

        packager.assert_public_tree_safe(SKILL_DIR)

    def test_secret_scan_prunes_inaccessible_ignored_directories(self) -> None:
        packager = load_packager()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            blocked = root / ".venv" / "lib64"
            blocked.mkdir(parents=True)
            (root / "public.md").write_text("public settings only", encoding="utf-8")
            blocked.chmod(0)
            try:
                packager.assert_public_tree_safe(root)
            finally:
                blocked.chmod(0o700)

    def test_secret_scan_does_not_use_pathlib_recursive_walk(self) -> None:
        packager = load_packager()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "public.md").write_text("public settings only", encoding="utf-8")
            with patch("pathlib.Path.rglob", side_effect=OSError("inaccessible junction")):
                packager.assert_public_tree_safe(root)

    def test_packager_creates_public_installable_skill_without_private_credentials(self) -> None:
        packager = load_packager()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "stb-invokeai-marketplace-studio.skill"
            packager.build_skill_archive(SKILL_DIR, output)

            with ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertIn("stb-invokeai-marketplace-studio/SKILL.md", names)
                self.assertIn("stb-invokeai-marketplace-studio/agents/openai.yaml", names)
                self.assertFalse(any("/private/" in name for name in names))
                packager.assert_archive_safe(archive)

    def test_public_repository_has_security_and_ci_controls(self) -> None:
        self.assertTrue((REPO_ROOT / "LICENSE").is_file())
        self.assertTrue((REPO_ROOT / "SECURITY.md").is_file())
        self.assertTrue((REPO_ROOT / ".github" / "workflows" / "ci.yml").is_file())
        gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("api_keys.yaml", gitignore)
        self.assertIn("*.private.skill", gitignore)

    def test_release_version_is_consistent(self) -> None:
        project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        mcp_source = (REPO_ROOT / "mcp" / "stb_invokeai_mcp.py").read_text(encoding="utf-8")

        self.assertEqual(project["project"]["version"], "0.2.0")
        self.assertIn('"version": "0.2.0"', mcp_source)

    def test_subject_extraction_uses_patched_rembg(self) -> None:
        project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))

        self.assertEqual(project["project"]["optional-dependencies"]["subject"], ["rembg[cpu]==2.0.75"])

    def test_subject_extraction_is_isolated_from_invokeai_environment(self) -> None:
        invokeai_installer = (REPO_ROOT / "scripts" / "install-invokeai.sh").read_text(encoding="utf-8")
        mcp_config = (REPO_ROOT / "mcp" / "mcp-config.toml.example").read_text(encoding="utf-8")
        workflow = (SKILL_DIR / "references" / "workflow.md").read_text(encoding="utf-8")

        self.assertNotIn('"rembg==', invokeai_installer)
        self.assertIn("scripts/install-local.sh", invokeai_installer)
        self.assertNotIn("invokeai/.venv/bin/python", mcp_config)
        self.assertNotIn("invokeai/.venv/bin/python", workflow)


if __name__ == "__main__":
    unittest.main()
