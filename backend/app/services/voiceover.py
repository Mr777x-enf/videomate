import asyncio, uuid
import edge_tts
from ..config import safe, VOICES
from .renderer import probe
from .storyboard import Problem


async def speak(text, voice):
    if voice not in VOICES:
        raise Problem("Invalid voice")
    path = "audio/" + uuid.uuid4().hex + ".mp3"
    for attempt in range(3):
        try:
            await asyncio.wait_for(
                edge_tts.Communicate(text, voice).save(str(safe(path))), 45
            )
            streams, duration = probe(safe(path))
            if "audio" in streams and duration > 0:
                return path, duration
        except Exception:
            pass
        safe(path).unlink(missing_ok=True)
        if attempt < 2:
            await asyncio.sleep(2**attempt)
    raise Problem("Speech generation failed. Check connection and retry.")
