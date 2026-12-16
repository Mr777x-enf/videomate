from PIL import Image, ImageOps
import numpy as np
from math import cos, pi


def motion(path, w, h, duration, reverse=False):
    from moviepy import VideoClip

    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    scale = min(image.width / w, image.height / h)

    def frame(t):
        progress = (1 - cos(pi * min(t / duration, 1))) / 2
        if reverse:
            progress = 1 - progress
        factor = scale / (1.035 + 0.105 * progress)
        width, height = w * factor, h * factor
        left = (image.width - width) * (0.22 + 0.56 * progress)
        top = (image.height - height) * (0.55 - 0.1 * progress)
        return np.asarray(
            image.resize(
                (w, h),
                Image.Resampling.BICUBIC,
                box=(left, top, left + width, top + height),
            )
        )

    return VideoClip(frame_function=frame, duration=duration)
