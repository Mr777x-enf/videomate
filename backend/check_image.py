"""Standalone, opt-in Pollinations verification. Never falls back to cached URLs."""

import secrets, os, io
from urllib.parse import quote
from PIL import Image
import httpx
from app.config import safe


def verify(prompt):
    token = os.getenv("POLLINATIONS_API_KEY")
    if not token or os.getenv("POLLINATIONS_FREE_CREDITS_ONLY") != "true":
        raise ValueError(
            "Configure a free-credit-only key and confirm POLLINATIONS_FREE_CREDITS_ONLY=true in .env"
        )
    url = "https://gen.pollinations.ai/image/" + quote(prompt, safe="")
    params = dict(
        model="black-forest-labs/flux.1-schnell",
        width=720,
        height=1280,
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
        im.convert("RGB").save(safe("temp/pollinations-check.jpg"), quality=95)
        return im.size


if __name__ == "__main__":
    try:
        print(
            "Decoded image",
            verify(
                "One golden reed beside a misty turquoise river, cinematic dawn light, no text"
            ),
        )
    except ValueError as e:
        raise SystemExit(str(e))
    except Exception as e:
        raise SystemExit("Image check failed: " + type(e).__name__)
