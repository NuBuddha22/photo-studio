import unittest

import numpy as np

from photo_studio.image_processing import (
    FILTER_NAMES,
    apply_color_adjustments,
    apply_filter,
    crop_image,
    flip_image,
    process_image,
    resize_image,
    rotate90,
    rotate_image,
)


class ImageProcessingTests(unittest.TestCase):
    def setUp(self):
        self.image = np.zeros((48, 64, 3), dtype=np.uint8)
        self.image[..., 0] = np.linspace(0, 255, 64, dtype=np.uint8)[None, :]
        self.image[..., 1] = np.linspace(0, 255, 48, dtype=np.uint8)[:, None]
        self.image[..., 2] = 128

    def test_rotate90(self):
        rotated = rotate90(self.image)
        self.assertEqual(rotated.shape, (64, 48, 3))
        np.testing.assert_array_equal(rotated, np.rot90(self.image, k=-1))

    def test_flip_image(self):
        flipped = flip_image(self.image, horizontal=True)
        np.testing.assert_array_equal(flipped, np.flip(self.image, axis=1))

    def test_crop_image(self):
        cropped = crop_image(self.image, 10, 5, 20, 10)
        self.assertEqual(cropped.shape, (10, 20, 3))
        np.testing.assert_array_equal(cropped, self.image[5:15, 10:30])

    def test_resize_image(self):
        resized = resize_image(self.image, 32, 24)
        self.assertEqual(resized.shape, (24, 32, 3))
        self.assertEqual(resized.dtype, np.uint8)

    def test_rotate_image(self):
        rotated = rotate_image(self.image, 15)
        self.assertGreater(rotated.shape[0], 48)
        self.assertGreater(rotated.shape[1], 64)
        self.assertEqual(rotated.shape[2], 3)

    def test_color_adjustments(self):
        darker = apply_color_adjustments(self.image, brightness=-20)
        brighter = apply_color_adjustments(self.image, brightness=20)
        self.assertLess(darker.mean(), self.image.mean())
        self.assertGreater(brighter.mean(), self.image.mean())

    def test_all_filters(self):
        for name in FILTER_NAMES:
            with self.subTest(filter=name):
                result = apply_filter(self.image, name)
                self.assertEqual(result.shape, self.image.shape)
                self.assertEqual(result.dtype, np.uint8)

    def test_unknown_filter(self):
        with self.assertRaises(ValueError):
            apply_filter(self.image, "Unknown")

    def test_process_image(self):
        result = process_image(self.image, filter_name="Pixelate", brightness=10)
        self.assertEqual(result.shape, self.image.shape)
        self.assertEqual(result.dtype, np.uint8)


if __name__ == "__main__":
    unittest.main()
