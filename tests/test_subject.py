import unittest

from PIL import Image

from stb_studio.subject import extract_subject


class SubjectTests(unittest.TestCase):
    def test_existing_transparency_is_used_without_remover(self) -> None:
        image = Image.new("RGBA", (80, 100), (0, 0, 0, 0))
        image.paste((220, 40, 50, 255), (10, 8, 70, 95))
        calls = 0

        def remover(_: Image.Image) -> Image.Image:
            nonlocal calls
            calls += 1
            return image

        result = extract_subject(image, remover=remover)

        self.assertEqual(calls, 0)
        self.assertEqual(result.mode, "RGBA")
        self.assertEqual(result.getchannel("A").getextrema(), (0, 255))

    def test_opaque_reference_uses_injected_remover(self) -> None:
        image = Image.new("RGB", (80, 100), (250, 250, 250))

        def remover(source: Image.Image) -> Image.Image:
            output = source.convert("RGBA")
            alpha = Image.new("L", source.size, 0)
            alpha.paste(255, (10, 10, 70, 90))
            output.putalpha(alpha)
            return output

        result = extract_subject(image, remover=remover)

        self.assertEqual(result.getchannel("A").getextrema(), (0, 255))
        self.assertIsNotNone(result.getchannel("A").getbbox())

    def test_empty_removal_result_is_rejected(self) -> None:
        image = Image.new("RGB", (80, 100), (250, 250, 250))

        with self.assertRaisesRegex(ValueError, "empty subject"):
            extract_subject(
                image,
                remover=lambda source: Image.new("RGBA", source.size, (0, 0, 0, 0)),
            )


if __name__ == "__main__":
    unittest.main()
