import cv2
import numpy as np

FILTER_NAMES = (
    "None",
    "Cartoon",
    "Watercolor",
    "Sketch",
    "Pixelate",
    "Glitch",
    "Vaporwave",
    "Retro Film",
    "Dreamy Bloom",
    "Blur",
    "Bokeh",
    "Fisheye",
    "Chromatic Aberration",
)


def _uint8(image):
    return np.clip(image, 0, 255).astype(np.uint8)


def rotate90(image, clockwise=True):
    return np.ascontiguousarray(np.rot90(image, k=-1 if clockwise else 1))


def flip_image(image, horizontal=True):
    return np.ascontiguousarray(np.flip(image, axis=1 if horizontal else 0))


def crop_image(image, x, y, width, height):
    image_height, image_width = image.shape[:2]
    x = max(0, min(x, image_width - 1))
    y = max(0, min(y, image_height - 1))
    width = max(1, min(width, image_width - x))
    height = max(1, min(height, image_height - y))
    return image[y : y + height, x : x + width].copy()


def resize_image(image, width, height):
    if width <= 0 or height <= 0:
        raise ValueError("Resize dimensions must be positive")
    image_height, image_width = image.shape[:2]
    interpolation = cv2.INTER_AREA if width * height < image_width * image_height else cv2.INTER_CUBIC
    return cv2.resize(image, (width, height), interpolation=interpolation)


def rotate_image(image, angle_degrees):
    height, width = image.shape[:2]
    center = (width / 2, height / 2)
    matrix = cv2.getRotationMatrix2D(center, angle_degrees, 1.0)
    cosine = abs(matrix[0, 0])
    sine = abs(matrix[0, 1])
    new_width = int(height * sine + width * cosine)
    new_height = int(height * cosine + width * sine)
    matrix[0, 2] += new_width / 2 - center[0]
    matrix[1, 2] += new_height / 2 - center[1]
    return cv2.warpAffine(
        image,
        matrix,
        (new_width, new_height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0),
    )


def apply_color_adjustments(image, brightness=0, contrast=100, saturation=100, temperature=0, tint=0, vignette=0):
    result = image.astype(np.float32)
    result = (result - 127.5) * (contrast / 100.0) + 127.5 + brightness

    temperature_value = temperature * 0.4
    result[..., 0] += temperature_value
    result[..., 2] -= temperature_value

    tint_value = tint * 0.4
    result[..., 1] += tint_value
    result[..., 0] -= tint_value * 0.25
    result[..., 2] -= tint_value * 0.25

    gray = np.dot(result, np.array([0.299, 0.587, 0.114], dtype=np.float32))
    result = gray[..., None] + (result - gray[..., None]) * (saturation / 100.0)

    if vignette:
        height, width = result.shape[:2]
        y, x = np.ogrid[:height, :width]
        center_x = max(width / 2, 1)
        center_y = max(height / 2, 1)
        distance = np.sqrt(((x - center_x) / center_x) ** 2 + ((y - center_y) / center_y) ** 2) / np.sqrt(2)
        mask = 1 - (vignette / 100.0) * 0.8 * np.clip(distance, 0, 1) ** 2
        result *= mask[..., None]

    return _uint8(result)


def cartoon_filter(image):
    color = cv2.edgePreservingFilter(image, flags=1, sigma_s=60, sigma_r=0.4)
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    gray = cv2.medianBlur(gray, 5)
    edges = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 7)
    return cv2.bitwise_and(color, cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB))


def watercolor_filter(image):
    smooth = cv2.bilateralFilter(image, 9, 75, 75)
    smooth = cv2.GaussianBlur(smooth, (3, 3), 0)
    hsv = cv2.cvtColor(smooth, cv2.COLOR_RGB2HSV)
    hsv[..., 1] = np.clip(hsv[..., 1].astype(np.float32) * 1.15, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)


def sketch_filter(image):
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    inverted = 255 - gray
    blurred = cv2.GaussianBlur(inverted, (21, 21), 0)
    sketch = cv2.divide(gray, 255 - blurred, scale=256)
    return cv2.cvtColor(sketch, cv2.COLOR_GRAY2RGB)


def pixelate_filter(image, pixel_size=12):
    height, width = image.shape[:2]
    small_width = max(1, width // pixel_size)
    small_height = max(1, height // pixel_size)
    small = cv2.resize(image, (small_width, small_height), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(small, (width, height), interpolation=cv2.INTER_NEAREST)


def glitch_filter(image, seed=0):
    result = image.copy()
    height, width = result.shape[:2]
    random = np.random.default_rng(seed)
    for _ in range(8):
        y = int(random.integers(0, height))
        slice_height = int(random.integers(1, max(2, height // 20)))
        end = min(height, y + slice_height)
        shift = int(random.integers(-max(1, width // 10), max(1, width // 10) + 1))
        result[y:end] = np.roll(result[y:end], shift, axis=1)
    result[..., 0] = np.roll(result[..., 0], 3, axis=1)
    result[..., 2] = np.roll(result[..., 2], -3, axis=1)
    return result


def vaporwave_filter(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 0] = (hsv[..., 0] + 45) % 180
    hsv[..., 1] *= 0.75
    hsv[..., 2] = np.clip(hsv[..., 2] * 1.1, 0, 255)
    result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    result[::4] = (result[::4].astype(np.float32) * 0.85).astype(np.uint8)
    return result


def retro_film_filter(image):
    sepia = np.array(
        [
            [0.393, 0.769, 0.189],
            [0.349, 0.686, 0.168],
            [0.272, 0.534, 0.131],
        ],
        dtype=np.float32,
    )
    result = np.dot(image.astype(np.float32), sepia.T)
    noise = np.random.default_rng(0).normal(0, 6, image.shape)
    result = _uint8(result + noise)
    return apply_color_adjustments(result, vignette=25)


def dreamy_bloom_filter(image):
    blurred = cv2.GaussianBlur(image, (0, 0), 10)
    return cv2.addWeighted(image, 0.65, blurred, 0.35, 20)


def blur_filter(image):
    return cv2.GaussianBlur(image, (0, 0), 5)


def bokeh_filter(image):
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    highlights = np.where((gray > 200)[..., None], image, 0).astype(np.uint8)
    soft = cv2.GaussianBlur(image, (0, 0), 3)
    glow = cv2.GaussianBlur(highlights, (0, 0), 15)
    return cv2.add(soft, glow)


def fisheye_filter(image):
    height, width = image.shape[:2]
    center_x = width / 2
    center_y = height / 2
    y, x = np.indices((height, width), dtype=np.float32)
    normalized_x = (x - center_x) / max(center_x, 1)
    normalized_y = (y - center_y) / max(center_y, 1)
    radius_squared = normalized_x**2 + normalized_y**2
    scale = 1 + 0.35 * radius_squared
    map_x = (center_x + normalized_x * center_x * scale).astype(np.float32)
    map_y = (center_y + normalized_y * center_y * scale).astype(np.float32)
    return cv2.remap(
        image,
        map_x,
        map_y,
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0),
    )


def chromatic_aberration_filter(image):
    result = image.copy()
    result[..., 0] = np.roll(image[..., 0], 2, axis=1)
    result[..., 2] = np.roll(image[..., 2], -2, axis=1)
    return result


FILTER_FUNCTIONS = {
    "Cartoon": cartoon_filter,
    "Watercolor": watercolor_filter,
    "Sketch": sketch_filter,
    "Pixelate": pixelate_filter,
    "Glitch": glitch_filter,
    "Vaporwave": vaporwave_filter,
    "Retro Film": retro_film_filter,
    "Dreamy Bloom": dreamy_bloom_filter,
    "Blur": blur_filter,
    "Bokeh": bokeh_filter,
    "Fisheye": fisheye_filter,
    "Chromatic Aberration": chromatic_aberration_filter,
}


def apply_filter(image, name):
    if name == "None":
        return image.copy()
    if name not in FILTER_FUNCTIONS:
        raise ValueError(f"Unknown filter: {name}")
    return FILTER_FUNCTIONS[name](image)


def process_image(image, filter_name="None", **color_settings):
    adjusted = apply_color_adjustments(image, **color_settings)
    return apply_filter(adjusted, filter_name)
