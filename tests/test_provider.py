import base64
import unittest
from io import BytesIO
from unittest.mock import Mock

from PIL import Image

from stb_studio.config import ProviderConfig
from stb_studio.provider import ImageProvider, OfflineBackgroundProvider, ProviderRequestError
from stb_studio.strategies import STRATEGIES


def _encoded_png() -> str:
    output = BytesIO()
    Image.new("RGB", (64, 64), (30, 80, 120)).save(output, format="PNG")
    return base64.b64encode(output.getvalue()).decode("ascii")


class FakeResponse:
    def __init__(self, *, ok: bool, status_code: int, payload: object, text: str = "") -> None:
        self.ok = ok
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self) -> object:
        return self._payload


class ProviderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = ProviderConfig(
            base_url="https://api.example/v1",
            api_key="top-secret",
            model="openai/gpt-image-2",
            timeout_seconds=9,
        )

    def test_decodes_openai_compatible_base64_image(self) -> None:
        session = Mock()
        session.post.return_value = FakeResponse(
            ok=True,
            status_code=200,
            payload={"data": [{"b64_json": _encoded_png()}]},
        )
        client = ImageProvider(self.config, session=session, retry_delays=())

        result = client.generate_background("clean studio background", 1024, 1024)

        self.assertEqual(result.size, (64, 64))
        _, kwargs = session.post.call_args
        self.assertEqual(kwargs["json"]["model"], "openai/gpt-image-2")
        self.assertEqual(kwargs["json"]["size"], "1024x1024")
        self.assertEqual(kwargs["timeout"], 9)

    def test_provider_error_does_not_echo_api_key(self) -> None:
        session = Mock()
        session.post.return_value = FakeResponse(
            ok=False,
            status_code=503,
            payload={},
            text="backend unavailable for top-secret",
        )
        client = ImageProvider(self.config, session=session, retry_delays=())

        with self.assertRaises(ProviderRequestError) as context:
            client.generate_background("studio", 1024, 1024)

        self.assertNotIn("top-secret", str(context.exception))
        self.assertIn("503", str(context.exception))

    def test_offline_provider_is_deterministic(self) -> None:
        provider = OfflineBackgroundProvider()

        first = provider.generate_background(STRATEGIES[0].background_prompt, 128, 128, strategy=STRATEGIES[0])
        second = provider.generate_background(STRATEGIES[0].background_prompt, 128, 128, strategy=STRATEGIES[0])

        self.assertEqual(first.tobytes(), second.tobytes())


if __name__ == "__main__":
    unittest.main()
