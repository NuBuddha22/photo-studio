from __future__ import annotations

import random
import zlib
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageChops, ImageEnhance, ImageOps


@dataclass(frozen=True)
class ParameterSpec:
    label: str
    minimum: float
    maximum: float
    default: float
    step: float = 1.0


@dataclass(frozen=True)
class EffectSpec:
    label: str
    parameters: dict[str, ParameterSpec]


@dataclass
class Effect:
    kind: str
    params: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.kind not in EFFECT_SPECS:
            raise ValueError(f"Unknown effect: {self.kind}")
        specs = EFFECT_SPECS[self.kind].parameters
        unknown = set(self.params) - set(specs)
        if unknown:
            raise ValueError(f"Unknown parameters for {self.kind}: {sorted(unknown)}")
        values = {name: spec.default for name, spec in specs.items()}
        values.update({name: float(value) for name, value in self.params.items()})
        for name, value in values.items():
            spec = specs[name]
            if not spec.minimum <= value <= spec.maximum:
                raise ValueError(f"{name} must be between {spec.minimum} and {spec.maximum}")
        self.params = values


EFFECT_SPECS: dict[str, EffectSpec] = {
    "brightness": EffectSpec(
        "Brightness",
        {"factor": ParameterSpec("Brightness", 0.2, 2.0, 1.0, 0.05)},
    ),
    "contrast": EffectSpec(
        "Contrast",
        {"factor": ParameterSpec("Contrast", 0.2, 2.5, 1.2, 0.05)},
    ),
    "saturation": EffectSpec(
        "Saturation",
        {"factor": ParameterSpec("Saturation", 0.0, 2.0, 1.3, 0.05)},
    ),
    "rgb_shift": EffectSpec(
        "RGB Shift",
        {"pixels": ParameterSpec("Shift", 0, 40, 8, 1)},
    ),
    "slice_glitch": EffectSpec(
        "Slice Glitch",
        {"intensity": ParameterSpec("Intensity", 0.0, 1.0, 0.6, 0.05)},
    ),
    "pixelate": EffectSpec(
        "Pixelate",
        {"size": ParameterSpec("Block size", 2, 64, 8, 1)},
    ),
    "kaleidoscope": EffectSpec(
        "Kaleidoscope",
        {"segments": ParameterSpec("Segments", 2, 12, 4, 1)},
    ),
    "vhs": EffectSpec(
        "VHS",
        {"intensity": ParameterSpec("Intensity", 0.0, 1.0, 0.6, 0.05)},
    ),
    "datamosh": EffectSpec(
        "Datamosh",
        {"strength": ParameterSpec("Strength", 0.0, 1.0, 0.5, 0.05)},
    ),
    "posterize": EffectSpec(
        "Posterize",
        {"bits": ParameterSpec("Bits", 1, 8, 4, 1)},
    ),
    "noise": EffectSpec(
        "Noise",
        {"amount": ParameterSpec("Amount", 0.0, 1.0, 0.2, 0.05)},
    ),
}

PRESET_NAMES = ["Original", "VHS Dream", "Digital Melt", "Kaleido Pop", "Chaos"]


def create_effect(kind: str, **params: float) -> Effect:
    return Effect(kind, params)


def preset_effects(name: str) -> list[Effect]:
    if name == "Original":
        return []
    if name == "VHS Dream":
        return [
            create_effect("vhs", intensity=0.65),
            create_effect("rgb_shift", pixels=6),
            create_effect("saturation", factor=1.25),
        ]
    if name == "Digital Melt":
        return [
            create_effect("pixelate", size=5),
            create_effect("slice_glitch", intensity=0.75),
            create_effect("datamosh", strength=0.65),
        ]
    if name == "Kaleido Pop":
        return [
            create_effect("kaleidoscope", segments=6),
            create_effect("saturation", factor=1.5),
            create_effect("contrast", factor=1.15),
        ]
    if name == "Chaos":
        return [
            create_effect("rgb_shift", pixels=14),
            create_effect("slice_glitch", intensity=0.9),
            create_effect("noise", amount=0.35),
            create_effect("posterize", bits=3),
        ]
    raise ValueError(f"Unknown preset: {name}")


def random_effects(rng: random.Random | None = None) -> list[Effect]:
    rng = rng or random.Random()
    kinds = rng.sample(list(EFFECT_SPECS), rng.randint(2, 4))
    effects = []
    for kind in kinds:
        params = {}
        for name, spec in EFFECT_SPECS[kind].parameters.items():
            value = rng.uniform(spec.minimum, spec.maximum)
            value = round(value / spec.step) * spec.step
            params[name] = min(spec.maximum, max(spec.minimum, value))
        effects.append(Effect(kind, params))
    return effects


def apply_effects(
    image: Image.Image,
    effects: list[Effect],
    frame_index: int = 0,
    previous_frame: Image.Image | None = None,
) -> Image.Image:
    result = image.convert("RGB")
    previous = previous_frame.convert("RGB") if previous_frame is not None else None
    for effect in effects:
        result = _apply_effect(result, effect, frame_index, previous)
    return result


def _apply_effect(
    image: Image.Image,
    effect: Effect,
    frame_index: int,
    previous_frame: Image.Image | None,
) -> Image.Image:
    kind = effect.kind
    params = effect.params
    if kind == "brightness":
        return ImageEnhance.Brightness(image).enhance(params["factor"])
    if kind == "contrast":
        return ImageEnhance.Contrast(image).enhance(params["factor"])
    if kind == "saturation":
        return ImageEnhance.Color(image).enhance(params["factor"])
    if kind == "rgb_shift":
        return _rgb_shift(image, int(params["pixels"]))
    if kind == "slice_glitch":
        return _slice_glitch(image, effect, frame_index)
    if kind == "pixelate":
        return _pixelate(image, int(params["size"]))
    if kind == "kaleidoscope":
        return _kaleidoscope(image, int(params["segments"]))
    if kind == "vhs":
        return _vhs(image, effect, frame_index)
    if kind == "datamosh":
        return _datamosh(image, previous_frame, params["strength"])
    if kind == "posterize":
        return ImageOps.posterize(image, int(params["bits"]))
    if kind == "noise":
        return _noise(image, effect, frame_index)
    raise ValueError(f"Unknown effect: {kind}")


def _rgb_shift(image: Image.Image, pixels: int) -> Image.Image:
    if pixels <= 0:
        return image
    array = np.asarray(image).copy()
    array[..., 0] = np.roll(array[..., 0], pixels, axis=1)
    array[..., 2] = np.roll(array[..., 2], -pixels, axis=1)
    return Image.fromarray(array)


def _slice_glitch(image: Image.Image, effect: Effect, frame_index: int) -> Image.Image:
    intensity = effect.params["intensity"]
    if intensity <= 0:
        return image
    array = np.asarray(image).copy()
    height, width = array.shape[:2]
    rng = np.random.default_rng(_seed(effect, frame_index))
    max_shift = max(1, int(width * 0.25 * intensity))
    for _ in range(int(2 + intensity * 10)):
        y = int(rng.integers(0, height))
        band_height = int(rng.integers(1, max(2, height // 6 + 1)))
        shift = int(rng.integers(-max_shift, max_shift + 1))
        end = min(height, y + band_height)
        array[y:end] = np.roll(array[y:end], shift, axis=1)
    return Image.fromarray(array)


def _pixelate(image: Image.Image, size: int) -> Image.Image:
    size = max(1, size)
    if size <= 1:
        return image
    width, height = image.size
    small = image.resize((max(1, width // size), max(1, height // size)), Image.Resampling.NEAREST)
    return small.resize(image.size, Image.Resampling.NEAREST)


def _kaleidoscope(image: Image.Image, segments: int) -> Image.Image:
    segments = max(2, segments)
    width, height = image.size
    tile_width = max(1, width // segments)
    tile_height = max(1, height // segments)
    tile = image.crop((0, 0, tile_width, tile_height))
    result = Image.new("RGB", image.size)
    for row, y in enumerate(range(0, height, tile_height)):
        for column, x in enumerate(range(0, width, tile_width)):
            current = tile
            if (row + column) % 2:
                current = ImageOps.mirror(current)
            if row % 2:
                current = ImageOps.flip(current)
            result.paste(current, (x, y))
    return result


def _vhs(image: Image.Image, effect: Effect, frame_index: int) -> Image.Image:
    intensity = effect.params["intensity"]
    if intensity <= 0:
        return image
    array = np.asarray(image).astype(np.float32)
    rng = np.random.default_rng(_seed(effect, frame_index))
    noise = rng.normal(0, 22 * intensity, array.shape[:2])[..., None]
    array += noise
    array[::3] *= 0.82
    shift = max(1, int(10 * intensity))
    array[..., 0] = np.roll(array[..., 0], shift, axis=1)
    array[..., 2] = np.roll(array[..., 2], -shift, axis=1)
    return Image.fromarray(np.clip(array, 0, 255).astype(np.uint8))


def _datamosh(
    image: Image.Image,
    previous_frame: Image.Image | None,
    strength: float,
) -> Image.Image:
    if strength <= 0:
        return image
    if previous_frame is not None:
        previous = previous_frame.convert("RGB").resize(image.size)
        blended = Image.blend(image, previous, strength)
    else:
        blended = image
    return ImageChops.offset(blended, int(24 * strength), 0)


def _noise(image: Image.Image, effect: Effect, frame_index: int) -> Image.Image:
    amount = effect.params["amount"]
    if amount <= 0:
        return image
    array = np.asarray(image).astype(np.float32)
    rng = np.random.default_rng(_seed(effect, frame_index))
    array += rng.normal(0, 45 * amount, array.shape)
    return Image.fromarray(np.clip(array, 0, 255).astype(np.uint8))


def _seed(effect: Effect, frame_index: int) -> int:
    value = f"{effect.kind}:{sorted(effect.params.items())}:{frame_index}"
    return zlib.crc32(value.encode("utf-8"))
