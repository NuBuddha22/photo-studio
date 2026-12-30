# Photo Studio

A Windows 11 desktop app for playful, real-time photo and video effects.

## Status

Early development. Stage 2 adds photo editing tools, real-time image filters, image saving, and click-to-toggle video playback.

## Stage 1: basic viewer

### Requirements

- Python 3.10 or newer

### Install and run

```powershell
py -m pip install -r requirements.txt
py main.py
```

### Use

- **Open Image…** opens and previews a photo.
- **Open Video…** opens a video with play, pause, and stop controls.
- Click the video preview to play or pause it.
- Codec support depends on your Windows installation.

### Tests

```powershell
py -m unittest discover -s tests
```

## Stage 2: photo editing

Open an image to enable the editing panel.

- Rotate left/right, flip horizontally/vertically, straighten, resize, and crop.
- Choose a real-time filter and adjust brightness, contrast, saturation, temperature, tint, and vignette.
- **Save Picture…** saves the current edited image and asks for PNG or JPG.
- **Reset Adjustments** restores the default color and filter settings.

## Proposed features

The full target feature set is listed below. Stages 1 and 2 are implemented; the remaining features are still proposed.

### Filters and effects (real-time)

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
