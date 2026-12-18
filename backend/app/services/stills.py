from bisect import bisect_right
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageOps


def atmosphere(pic, weather, t):
    w, h = pic.size
    draw = ImageDraw.Draw(pic, "RGBA")
    for i in range(70):
        depth = 0.35 + (i % 7) / 10
        x = (i * 0.618 + 0.04 * sin(t + i)) % 1 * w
        y = (i * 0.397 + t * depth * 0.18) % 1 * h
        if weather.startswith("rain"):
            x = (x - t * w * 0.17) % w
            y = (y + t * h * 0.85) % h
            draw.line((x, y, x - 5, y + 22 * depth), (202, 224, 255, 87), 2)
        elif weather in ("mist", "fog", "smoke"):
            if i < 12:
                draw.ellipse(
                    (x - w * 0.4, h - y * 0.5, x + w * 0.4, h * 1.3 - y * 0.5),
                    (235, 242, 250, 5),
                )
        else:
            if not weather.startswith("snow"):
                y = h - y
            color = (
                (255, 183, 90, 155)
                if weather in ("embers", "dust")
                else (255, 255, 255, 155)
            )
            r = depth * 3
            draw.ellipse((x - r, y - r, x + r, y + r), color)


def motion(path, w, h, duration, reverse=False, timeline=None):
    from moviepy import VideoClip

    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    scale = min(image.width / w, image.height / h)
    cuts = timeline.cuts if timeline else [0, duration]
    # Blend two camera planes gently at the edges of the central subject.
    mask = (
        Image.radial_gradient("L")
        .point(lambda p: max(0, min(255, (170 - p) * 3)))
        .resize((w, h))
    )

    def crop(zoom, x, y):
        width, height = w * scale / zoom, h * scale / zoom
        left = (image.width - width) * x
        top = (image.height - height) * y
        return image.resize(
            (w, h),
            Image.Resampling.BICUBIC,
            box=(left, top, left + width, top + height),
        )

    def frame(t):
        shot = min(bisect_right(cuts, t) - 1, len(cuts) - 2)
        u = (t - cuts[shot]) / (cuts[shot + 1] - cuts[shot])
        progress = (1 - cos(pi * u)) / 2
        if (shot + int(reverse)) % 2:
            progress = 1 - progress
        x = 0.22 + 0.56 * progress
        y = 0.55 - 0.1 * progress
        zoom = 1.035 + 0.105 * progress + 0.17 * (shot % 2)
        pic = crop(zoom, x, y)
        if timeline:
            # Limit disparity even for sources with unusual aspect ratios.
            dx = (
                (progress - 0.5)
                * 0.014
                * w
                * scale
                / max(1, image.width - w * scale / zoom)
            )
            front = crop(zoom + 0.009, x + dx, y)
            pic = Image.composite(front, pic, mask)
            if timeline.weather:
                atmosphere(pic, timeline.weather.group(), t)
        return np.asarray(pic)

    return VideoClip(frame_function=frame, duration=duration)
