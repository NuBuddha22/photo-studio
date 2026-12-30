import tempfile
import unittest
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

from photo_studio.effects import create_effect
from photo_studio.media import (
    export_gif,
    export_image,
    export_media,
    export_mp4,
    load_image,
    load_media,
    load_video,
    media_type,
)


class MediaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.frames = [
            Image.new("RGB", (32, 24), (index * 30, 80, 160)) for index in range(4)
        ]

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_image_load_and_export(self) -> None:
        source = self.root / "source.png"
        self.frames[0].save(source)
        media = load_image(source)
        self.assertEqual(media.kind, "image")
        self.assertEqual(media.size, (32, 24))
        destination = self.root / "result.png"
        export_media(media, [create_effect("brightness", factor=1.2)], destination)
        self.assertTrue(destination.exists())
        with Image.open(destination) as result:
            self.assertEqual(result.size, (32, 24))

    def test_gif_export(self) -> None:
        destination = self.root / "result.gif"
        export_gif(self.frames, destination, fps=10)
        with Image.open(destination) as result:
            self.assertEqual(result.n_frames, 4)

    def test_mp4_export_and_video_load(self) -> None:
        destination = self.root / "result.mp4"
        export_mp4(self.frames, destination, fps=10)
        frame_count, _ = imageio_ffmpeg.count_frames_and_secs(str(destination))
        self.assertEqual(frame_count, 4)
        full_rate = load_video(destination, max_width=16, max_fps=10, max_frames=10)
        self.assertEqual(len(full_rate.frames), 4)
        sampled = load_video(destination, max_width=16, max_fps=5, max_frames=10)
        self.assertEqual(len(sampled.frames), 2)
        self.assertEqual(sampled.kind, "video")
        self.assertLessEqual(sampled.frames[0].width, 16)

    def test_video_export_uses_full_source_beyond_preview_limit(self) -> None:
        source = self.root / "source.mp4"
        export_mp4(self.frames, source, fps=10)
        media = load_video(source, max_width=16, max_fps=5, max_frames=1)
        self.assertEqual(len(media.frames), 1)
        destination = self.root / "full.mp4"
        export_media(media, [create_effect("brightness", factor=1.1)], destination)
        frame_count, _ = imageio_ffmpeg.count_frames_and_secs(str(destination))
        self.assertEqual(frame_count, 4)

    def test_load_media_rejects_unknown_extension(self) -> None:
        source = self.root / "notes.txt"
        source.write_text("not media")
        with self.assertRaises(ValueError):
            load_media(source)

    def test_export_image_directly(self) -> None:
        destination = self.root / "direct.jpg"
        export_image(self.frames[0], destination)
        self.assertTrue(destination.exists())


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
