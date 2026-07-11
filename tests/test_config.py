import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from stb_studio.config import ProviderConfig, load_config, load_invokeai_provider_config


class ConfigTests(unittest.TestCase):
    def test_environment_overrides_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = Path(temp_dir) / "config.yaml"
            config_file.write_text(
                "provider:\n"
                "  base_url: https://example.invalid\n"
                "  api_key: file-secret\n"
                "  model: file-model\n",
                encoding="utf-8",
            )

            with patch.dict(
                os.environ,
                {
                    "STB_API_BASE_URL": "https://env.invalid/v1",
                    "STB_API_KEY": "env-secret",
                    "STB_MODEL": "env-model",
                },
                clear=False,
            ):
                config = load_config(config_file)

        self.assertEqual(config.provider.base_url, "https://env.invalid")
        self.assertEqual(config.provider.api_key, "env-secret")
        self.assertEqual(config.provider.model, "env-model")

    def test_provider_repr_masks_api_key(self) -> None:
        config = ProviderConfig(
            base_url="https://api.example",
            api_key="secret-value",
            model="openai/gpt-image-2",
        )

        self.assertNotIn("secret-value", repr(config))
        self.assertIn("api_key_configured=True", repr(config))

    def test_empty_api_key_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "API key"):
            ProviderConfig(
                base_url="https://api.example",
                api_key=" ",
                model="openai/gpt-image-2",
            )

    def test_loads_existing_invokeai_provider_without_printing_secret(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "api_keys.yaml").write_text(
                "external_openai_api_key: invoke-secret\n"
                "external_openai_base_url: https://api.provod.ai/v1\n",
                encoding="utf-8",
            )

            config = load_invokeai_provider_config(root, model="openai/gpt-image-2")

        self.assertEqual(config.base_url, "https://api.provod.ai")
        self.assertEqual(config.api_key, "invoke-secret")
        self.assertNotIn("invoke-secret", repr(config))


if __name__ == "__main__":
    unittest.main()
