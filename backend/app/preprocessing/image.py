"""Screenshot preprocessing, shared by training and the API."""
import io

import numpy as np
from PIL import Image

SIZE = 224
Image.MAX_IMAGE_PIXELS = 40_000_000


def load(source) -> np.ndarray:
    """path or bytes -> uint8 RGB (224, 224, 3), aspect ratio kept (letterbox).
    Values stay in 0-255: the models rescale internally."""
    if isinstance(source, (bytes, bytearray)):
        source = io.BytesIO(source)
    try:
        with Image.open(source) as im:
            im = im.convert("RGB")
            im.thumbnail((SIZE, SIZE), Image.Resampling.BILINEAR)
            canvas = Image.new("RGB", (SIZE, SIZE), (0, 0, 0))
            canvas.paste(im, ((SIZE - im.width) // 2, (SIZE - im.height) // 2))
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as e:
        raise ValueError("The file is not a readable image.") from e
    return np.asarray(canvas, dtype="uint8")
