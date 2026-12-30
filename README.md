# Photo Studio

Photo Studio is a Windows 11 desktop app for playful photo and video effects. It provides real-time previews, stackable and reorderable effects, presets, randomization, and manual parameter controls.

## Features

- Open PNG, JPEG, BMP, and WebP images.
- Open MP4, MOV, MKV, WebM, AVI, and M4V videos.
- Apply brightness, contrast, saturation, RGB shift, slice glitch, pixelate, kaleidoscope, VHS, datamosh, posterize, and noise effects.
- Add, remove, and reorder effects in a stack.
- Use presets or generate a random effect combination.
- Adjust effect parameters with sliders.
- Play and pause video previews.
- Export PNG, JPEG, BMP, WebP, GIF, and MP4 files.

Video previews use a smaller frame sample for responsiveness. GIF and MP4 exports process the full source video.

## Setup on Windows 11

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/). Choose an installer option that includes Tkinter; the standard python.org Windows installer includes it.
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

`imageio-ffmpeg` supplies the FFmpeg executable used for video decoding and encoding, so FFmpeg does not need to be installed separately.

## Usage

1. Click **Open Image** or **Open Video**.
2. Choose a preset and click **Apply Preset**, click **Randomize**, or add effects individually.
3. Select an effect in the stack to adjust its parameters. Use **Up** and **Down** to change the effect order.
4. Click **Export** and choose a PNG, JPEG, GIF, or MP4 destination.

## Tests

Run the effects and media tests with:

```powershell
python -m unittest discover -s tests -v
```

The tests cover deterministic effects, preset and random-effect validation, image loading, GIF export, MP4 encoding, video decoding, and frame sampling.
