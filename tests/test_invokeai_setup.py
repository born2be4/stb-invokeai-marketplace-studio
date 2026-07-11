import tempfile
import unittest
from pathlib import Path

from stb_studio.invokeai_setup import build_model_install_payload, load_model_catalog, patch_invokeai_tree


class InvokeAiSetupTests(unittest.TestCase):
    def test_catalog_contains_only_approved_provod_models(self) -> None:
        catalog = load_model_catalog(Path(__file__).resolve().parents[1] / "config" / "models.yaml")

        self.assertEqual(
            [model["provider_model_id"] for model in catalog],
            [
                "openai/gpt-image-2",
                "google/gemini-3-pro-image",
                "google/gemini-3.1-flash-image",
                "google/gemini-3.1-flash-lite-image",
            ],
        )

    def test_patches_invokeai_6136_idempotently(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir) / "invokeai"
            provider = root / "app/services/external_generation/providers/openai.py"
            dependencies = root / "app/api/dependencies.py"
            provider.parent.mkdir(parents=True)
            dependencies.parent.mkdir(parents=True)
            provider.write_text(
                "        model_id = request.model.provider_model_id\n"
                "        is_gpt_image = model_id in self._GPT_IMAGE_MODELS\n"
                "        timeout = self._MODEL_TIMEOUTS.get(model_id, self._DEFAULT_TIMEOUT)\n"
                "        base_url = (self._app_config.external_openai_base_url or \"https://api.openai.com\").rstrip(\"/\")\n"
                "        headers = {\"Authorization\": f\"Bearer {api_key}\"}\n"
                "            if is_gpt_image:\n"
                "                payload[\"output_format\"] = \"png\"\n"
                "            if is_gpt_image:\n"
                "                data[\"output_format\"] = \"png\"\n",
                encoding="utf-8",
            )
            dependencies.write_text(
                "        sync_configured_external_starter_models(\n"
                "            configured_provider_ids=configured_external_providers,\n",
                encoding="utf-8",
            )

            first = patch_invokeai_tree(root)
            second = patch_invokeai_tree(root)

            self.assertEqual(first.changed_files, 2)
            self.assertEqual(second.changed_files, 0)
            self.assertIn('model_name = model_id.rsplit("/", 1)[-1]', provider.read_text(encoding="utf-8"))
            self.assertIn("use_provod_compat", provider.read_text(encoding="utf-8"))
            self.assertIn('configured_external_providers.discard("openai")', dependencies.read_text(encoding="utf-8"))

    def test_gpt_image_payload_exposes_portrait_and_reference_modes(self) -> None:
        catalog = load_model_catalog(Path(__file__).resolve().parents[1] / "config" / "models.yaml")

        payload = build_model_install_payload(catalog[0])

        self.assertEqual(payload["capabilities"]["modes"], ["txt2img", "img2img"])
        self.assertTrue(payload["capabilities"]["supports_reference_images"])
        self.assertEqual(
            payload["capabilities"]["aspect_ratio_sizes"]["2:3"],
            {"width": 1024, "height": 1536},
        )


if __name__ == "__main__":
    unittest.main()
