# Execution model

Axios submits an immutable brief to FastAPI. A transaction creates the project and job before a bounded thread pool opens a separate SQLAlchemy session. The browser polls job IDs. Scene completion advances progress to 95% and final validation unlocks 100%.

Gemini returns JSON. Pydantic validates the ordered scene numbers, text and count. A voice change invalidates every audio track. An edit to one narration only invalidates that track. Changed visual descriptions invalidate the corresponding visual.

Edge produces MP3s. The optional Pexels path retrieves MP4s. Pollinations generates a still from each visual prompt and style. Pillow checks image format and dimensions before saving a JPEG. MoviePy samples a moving crop for stills, or loops cropped footage, fades at cuts and uses the speech duration as the scene clock. FFmpeg assembles a constant-frame-rate fast-start file. FFprobe checks codec, size, frame rate, pixel format and duration before the output is moved into permanent storage. Individual frame boundaries are quantized to 1/24 second.

The worker queue lives in memory. Persistent jobs support diagnosis and restart recovery, not distributed processing. Use one server process.
