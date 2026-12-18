import asyncio, uuid
import edge_tts
from ..config import safe, VOICES
from .renderer import probe
from .storyboard import Problem


async def speak(text, voice):
    if voice not in VOICES:
        raise Problem("Invalid voice")
    path = "audio/" + uuid.uuid4().hex + ".mp3"
    metadata = safe(path).with_suffix(".jsonl")
    for attempt in range(3):
        try:
            await asyncio.wait_for(
                edge_tts.Communicate(text, voice, boundary="WordBoundary").save(
                    str(safe(path)), str(metadata)
                ),
                45,
            )
            streams, duration = probe(safe(path))
            if "audio" in streams and duration > 0:
                return path, duration
        except Exception:
            pass
        metadata.unlink(missing_ok=True)
        safe(path).unlink(missing_ok=True)
        if attempt < 2:
            await asyncio.sleep(2**attempt)
    raise Problem("Speech generation failed. Check connection and retry.")
