"""Standalone, opt-in Pollinations verification. Never falls back to cached URLs."""

import secrets, os, io
from urllib.parse import quote
from PIL import Image
import httpx
from ..config import safe
from .storyboard import Problem
import uuid


def verify(prompt, orientation="portrait", destination="temp/pollinations-check.jpg"):
    token = os.getenv("POLLINATIONS_API_KEY")
    if not token or os.getenv("POLLINATIONS_FREE_CREDITS_ONLY") != "true":
        raise ValueError(
            "Configure a free-credit-only key and confirm POLLINATIONS_FREE_CREDITS_ONLY=true in .env"
        )
    url = "https://gen.pollinations.ai/image/" + quote(prompt, safe="")
    params = dict(
        model="black-forest-labs/flux.1-schnell",
        width=720 if orientation == "portrait" else 1280,
        height=1280 if orientation == "portrait" else 720,
        seed=secrets.randbelow(2147483647),
    )
    data = io.BytesIO()
    with httpx.stream(
        "GET",
        url,
        params=params,
        headers={"Authorization": "Bearer " + token},
        timeout=100,
    ) as r:
        if r.status_code in (401, 403):
            raise Problem("Pollinations rejected the key. Check image permissions.")
        if r.status_code == 402:
            raise Problem(
                "Pollinations requires more credits. Wait for free credits or check the account."
            )
        if r.status_code == 429:
            raise Problem("Pollinations rate limit reached. Wait before retrying.")
        if r.status_code != 200:
            raise ValueError(f"Pollinations returned HTTP {r.status_code}")
        if not r.headers.get("content-type", "").startswith("image/"):
            raise ValueError("Expected an image")
        for chunk in r.iter_bytes(65536):
            if data.tell() + len(chunk) > 20000000:
                raise ValueError("Oversize response")
            data.write(chunk)
    with Image.open(data) as im:
        if (
            im.format not in ("PNG", "JPEG", "WEBP")
            or not 100000 <= im.width * im.height <= 16000000
        ):
            raise ValueError("Invalid dimensions or format")
        im.load()
        im.convert("RGB").save(safe(destination), quality=95)
        return im.size


def generate(scene, project):
    path = "visuals/" + uuid.uuid4().hex + ".jpg"
    try:
        verify(
            f"{scene.visual_prompt}. Style: {project.visual_style}. No lettering or watermarks.",
            project.orientation,
            path,
        )
    except Problem:
        raise
    except Exception as exc:
        safe(path).unlink(missing_ok=True)
        raise Problem(
            "Pollinations failed to return a valid image. Retry this scene."
        ) from exc
    return path, "https://pollinations.ai", "Pollinations AI"
