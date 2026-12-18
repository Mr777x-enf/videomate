"""Scene-local edit decisions shared by picture, captions and sound."""

from bisect import bisect_right
import json
import re
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..config import safe


def words(scene, duration):
    metadata = safe(scene.audio_path).with_suffix(".jsonl")
    try:
        rows = [json.loads(line) for line in metadata.read_text("utf8").splitlines()]
        cues = [
            (r["offset"] / 1e7, r["text"])
            for r in rows
            if r["type"] == "WordBoundary" and r["text"].strip()
        ]
        if (
            cues
            and all(0 <= t < duration for t, _ in cues)
            and cues == sorted(cues, key=lambda c: c[0])
        ):
            return cues
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    # Older projects have only the transcript. Allow more time for longer words.
    tokens = scene.narration.split()
    weights = [len(token) + 3 for token in tokens]
    unit = duration / max(1, sum(weights))
    return [
        (start * unit, token) for start, token in zip(np.cumsum([0] + weights), tokens)
    ]


def font(size):
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


class Timeline:
    def __init__(self, scene, duration, width, height):
        self.duration = duration
        self.w, self.h = width, height
        cues = words(scene, duration)
        self.times = [t for t, _ in cues]
        self.tokens = [word for _, word in cues]
        self.cuts = [0.0]
        while duration - self.cuts[-1] > 4:
            start = self.cuts[-1]
            goal = start + min(3, (duration - start) / 2)
            candidates = [
                t for t in self.times if start + 2 <= t <= min(start + 4, duration - 2)
            ]
            self.cuts.append(min(candidates, key=lambda t: abs(t - goal), default=goal))
        self.cuts.append(duration)
        self.flash = next(
            (
                t
                for t, word in cues
                if word.lower().strip(".,!?") in {"lightning", "thunder", "thunderbolt"}
            ),
            None,
        )
        self.weather = re.search(
            r"\b(rain|raining|rainy|snow|snowing|snowy|smoke|fog|mist|dust|embers)\b",
            (scene.visual_prompt + " " + scene.narration).lower(),
        )
        self.face = font(round(min(width, height) * 0.056))
        self.groups = []
        start = 0
        for i in range(len(cues)):
            line = " ".join(self.tokens[start : i + 1])
            if i > start and (
                i - start >= 4 or self.face.getlength(line) > width * 0.82
            ):
                self.groups.extend([(start, i)] * (i - start))
                start = i
        self.groups.extend([(start, len(cues))] * (len(cues) - start))
        self.cache = {}

    def caption(self, index):
        if index in self.cache:
            return self.cache[index]
        start, end = self.groups[index]
        face = self.face
        line = " ".join(self.tokens[start:end])
        pad = round(min(self.w, self.h) * 0.027)
        width = round(face.getlength(line)) + 2 * pad
        tile = Image.new("RGBA", (width, face.size + 2 * pad))
        draw = ImageDraw.Draw(tile)
        draw.rounded_rectangle(
            (0, 0, width - 1, tile.height - 1), radius=pad, fill=(7, 12, 22, 205)
        )
        x = pad
        for j in range(start, end):
            draw.text(
                (x, tile.height // 2),
                self.tokens[j],
                font=face,
                anchor="lm",
                fill="#ffdf60" if j == index else "white",
            )
            x += face.getlength(self.tokens[j] + " ")
        if width > self.w * 0.92:
            tile = tile.resize((int(self.w * 0.92), tile.height))
        self.cache[index] = tile
        return tile

    def decorate(self, clip, previous):
        def frame(get_frame, t):
            pic = Image.fromarray(get_frame(t)).convert("RGB")
            if previous is not None and t < 0.22:
                pic = Image.blend(Image.fromarray(previous), pic, t / 0.22)
            if self.flash is not None and 0 <= t - self.flash < 0.26:
                pic = Image.blend(
                    pic,
                    Image.new("RGB", pic.size, "white"),
                    0.32 * (1 - (t - self.flash) / 0.26) ** 2,
                )
            index = bisect_right(self.times, t) - 1
            if index >= 0:
                tile = self.caption(index)
                pic.paste(
                    tile,
                    ((self.w - tile.width) // 2, int(self.h * 0.82) - tile.height // 2),
                    tile,
                )
            return np.asarray(pic)

        return clip.transform(frame)


def soundtrack(path, timelines):
    """Mix a quiet original chord progression and timed accents into mono PCM."""
    with wave.open(str(path), "rb") as src:
        rate = src.getframerate()
        voice = np.frombuffer(src.readframes(src.getnframes()), "<i2").astype(
            np.float32
        )
    bed = np.zeros_like(voice)
    rng = np.random.default_rng(7)

    def event(offset, length, chord=()):
        start = round(offset * rate)
        part = bed[start : start + round(length * rate)]
        t = np.arange(len(part), dtype=np.float32) / rate
        envelope = np.sin(np.pi * t / length) ** 2
        if chord:
            for freq in chord:
                part += 155 * envelope * np.sin(2 * np.pi * freq * t)
        else:
            noise = rng.standard_normal(len(t)).astype(np.float32)
            part += (
                1600
                * envelope
                * np.convolve(noise, np.ones(64) / 64, mode="same")[: len(t)]
                if len(t)
                else 0
            )

    chords = [
        (146.83, 220, 293.66),
        (116.54, 174.61, 261.63),
        (130.81, 196, 329.63),
        (110, 164.81, 246.94),
    ]
    offset = 0
    beat = 0
    for timeline in timelines:
        for cut in timeline.cuts[:-1]:
            event(offset + cut, 4.5, chords[beat % len(chords)])
            if offset + cut > 0:
                event(offset + cut - 0.14, 0.3)
            beat += 1
        if timeline.flash is not None:
            event(offset + timeline.flash, 1.2)
        offset += timeline.duration
    fade = min(len(bed), rate)
    bed[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(str(path), "wb") as dst:
        dst.setparams((1, 2, rate, 0, "NONE", ""))
        dst.writeframes(np.clip(voice + bed, -32768, 32767).astype("<i2").tobytes())
