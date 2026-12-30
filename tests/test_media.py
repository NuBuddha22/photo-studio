import unittest

from photo_studio.media import media_type


class MediaTypeTests(unittest.TestCase):
    def test_image_files(self):
        for path in (
            "photo.jpg",
            "photo.JPEG",
            "photo.png",
            "photo.webp",
            "photo.bmp",
            "photo.tiff",
            "photo.heic",
        ):
            with self.subTest(path=path):
                self.assertEqual(media_type(path), "image")

    def test_video_files(self):
        for path in (
            "movie.mp4",
            "movie.MOV",
            "movie.avi",
            "movie.mkv",
            "movie.webm",
            "movie.gif",
        ):
            with self.subTest(path=path):
                self.assertEqual(media_type(path), "video")

    def test_unknown_files(self):
        self.assertIsNone(media_type("notes.txt"))
        self.assertIsNone(media_type("archive.zip"))


if __name__ == "__main__":
    unittest.main()
