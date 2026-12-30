# Photo Studio

Photo Studio is a Windows 11 desktop app for playful photo and video effects. It combines a Qt image editor with real-time previews, stackable and reorderable effects, presets, randomization, manual parameter controls, image saving, and media export.

Early development. Stage 2 adds photo editing tools, real-time image filters, image saving, and click-to-toggle video playback.

## Features

- Open PNG, JPEG, BMP, and WebP images.
- Open MP4, MOV, MKV, WebM, AVI, and M4V videos.
- Rotate, flip, straighten, resize, and crop images.
- Apply real-time color and stylized filters with adjustable brightness, contrast, saturation, temperature, tint, and vignette.
- Apply brightness, contrast, saturation, RGB shift, slice glitch, pixelate, kaleidoscope, VHS, datamosh, posterize, and noise effects.
- Add, remove, and reorder effects in a stack.
- Use presets or generate a random effect combination.
- Adjust effect parameters with spin boxes.
- Save the current edited image as PNG or JPG with **Save Picture**.
- Play, pause, and stop video previews, including effects-enabled previews; click the video preview to play or pause it.
- Export PNG, JPEG, BMP, WebP, GIF, and MP4 files.

Video previews use a smaller frame sample for responsiveness. GIF and MP4 exports process the full source video.

## Setup on Windows 11

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/).
2. Open PowerShell in this repository folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

4. Install the app dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

5. Start Photo Studio:

   ```powershell
   python -m photo_studio
   ```

You can also start it with `py main.py`. The `imageio-ffmpeg` package supplies the FFmpeg executable used for video decoding and encoding, so FFmpeg does not need to be installed separately.

## Usage

1. Click **Open Image** or **Open Video**.
2. Use the **Filters** tab to edit an image or adjust its color and filter settings.
3. Use **Save Picture** to save the current edited image as PNG or JPG.
4. Use the **Effects** tab to choose a preset, randomize an effect combination, or add effects individually.
5. Select an effect in the stack to adjust its parameters. Use **Up** and **Down** to change the effect order.
6. Click **Export** and choose a destination. Video previews can be played, paused, and stopped with the playback controls or by clicking the preview.

Codec support depends on your Windows installation.

## Tests

Run the effects, image-processing, and media tests with:

```powershell
python -m unittest discover -s tests -v
```

The tests cover deterministic effects, preset and random-effect validation, image editing, image loading, GIF export, MP4 encoding, video decoding, and frame sampling.

## Proposed features

The following features are still proposed rather than implemented:

### Filters and effects

- **Color:** saturation, contrast, brightness, temperature, tint, and vignette.
- **Stylized:** cartoon/cartoon outline, watercolor, sketch, pixelate, glitch, vaporwave, retro film, and dreamy bloom.
- **Audio-reactive (optional, for video with audio):** beat pulse, bass zoom, frequency color, and beat cuts.
- **Playful overlays:** sticker and AR overlays.
- **Lens:** blur, bokeh, fisheye, and chromatic aberration.
- **Video transitions:** glitch, zoom, fade, freeze frame, reverse, and speed ramp.

### Editing tools

- Import images and video, with optional camera/webcam input.
- Crop, rotate, flip, straighten, and resize.
- Trim and split video, reorder clips, control speed, and reverse clips.
- Layers, masks, stickers, text, and shapes.
- Undo/redo, reset, before/after comparison, presets, and save/load project.
- Fullscreen preview and playback controls.

### Import formats

- **Photos:** JPG/JPEG, PNG, WebP, BMP, TIFF, and potentially HEIC.
- **Video:** MP4, MOV, AVI, MKV, WebM, and GIF.
- **Audio:** MP3, WAV, M4A/AAC, and FLAC for reactive effects.
- **Presets/projects:** JSON, potentially.

### Export formats

- **Photos:** JPG, PNG, WebP, TIFF, and potentially BMP.
- **Video:** MP4 (H.264/AAC), MOV, WebM, and GIF.
- Potential export of presets and project files.

### Other features

- Presets and favorites
- Batch processing
- Drag-and-drop importing
- Dark/light theme
- Keyboard shortcuts
- Local processing and privacy
- Hardware acceleration
- Low-spec mode
- Crash recovery
- Tutorials
