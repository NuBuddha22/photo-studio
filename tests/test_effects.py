import random
import unittest

from PIL import Image

from photo_studio.effects import (
    EFFECT_SPECS,
    PRESET_NAMES,
    apply_effects,
    create_effect,
    preset_effects,
    random_effects,
)


class EffectsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.image = Image.new("RGB", (32, 24), (100, 120, 140))

    def test_brightness_changes_pixels(self) -> None:
        result = apply_effects(self.image, [create_effect("brightness", factor=1.5)])
        self.assertEqual(result.size, self.image.size)
        self.assertNotEqual(result.tobytes(), self.image.tobytes())

    def test_effects_are_deterministic_for_same_frame(self) -> None:
        effects = [create_effect("slice_glitch", intensity=0.8), create_effect("noise", amount=0.4)]
        first = apply_effects(self.image, effects, frame_index=3)
        second = apply_effects(self.image, effects, frame_index=3)
        self.assertEqual(first.tobytes(), second.tobytes())

    def test_effect_stack_can_be_reordered(self) -> None:
        effects = [create_effect("posterize", bits=2), create_effect("brightness", factor=1.4)]
        forward = apply_effects(self.image, effects)
        backward = apply_effects(self.image, list(reversed(effects)))
        self.assertNotEqual(forward.tobytes(), backward.tobytes())

    def test_presets_produce_valid_effects(self) -> None:
        for name in PRESET_NAMES:
            effects = preset_effects(name)
            result = apply_effects(self.image, effects)
            self.assertEqual(result.size, self.image.size)
            for effect in effects:
                self.assertIn(effect.kind, EFFECT_SPECS)

    def test_random_effects_are_valid_and_seeded(self) -> None:
        first = random_effects(random.Random(7))
        second = random_effects(random.Random(7))
        self.assertEqual(
            [(effect.kind, effect.params) for effect in first],
            [(effect.kind, effect.params) for effect in second],
        )
        apply_effects(self.image, first)

    def test_unknown_effect_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            create_effect("not_an_effect")


if __name__ == "__main__":
    unittest.main()
