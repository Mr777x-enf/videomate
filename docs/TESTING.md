# Validation log

Run .\scripts\test.ps1 from the root. The default temporary SQLite file is isolated. For PostgreSQL set TEST_DATABASE_URL to an isolated disposable database ending in _test using postgresql+psycopg, then run the same command. Never point this variable at the development database.

- Nine pytest cases passed on PostgreSQL 18 and separately on temporary SQLite. Cases cover ordered lists of 3–5 scenes, missing keys, simulated Gemini 404/429/503, validated inputs, voice list, CRUD, stale asset invalidation, job progress, duplicate rejection, interruption recovery, a real landscape render with fixture media, range playback, downloads and still-image motion. Provider returns are mocked in the workflow test. MoviePy emitted NumPy deprecation warnings.
- Alembic upgrade head applied to reelcraft_ai and a separate PostgreSQL test instance. Alembic check on the test instance reported no pending operations.
- npm install, npm run lint and npm run build passed. Both local servers responded over HTTP. Interactive browser testing remains outstanding.
- Live Gemini returned three scenes and later four after a 503 high-demand retry. The initial live four-scene API job failed, the subsequent direct service test passed.
- Edge returned an MP3 and the six catalog names were checked. Three moving gradient fixtures with the speech track produced 720x1280 H.264 at 24 fps with 13.416667 seconds of video and 13.403220 seconds of AAC. Peak signed PCM amplitude was 15003. This checks signal presence, not subjective voice quality.
- Pollinations returned 401 anonymously. Authenticated key metadata succeeded. No authenticated generation, live Pexels download, full prompt-to-download run or showcase is claimed.

For release, generate a real new image, inspect its content, then connect the worker. Verify regeneration changes the image, edit narration, listen to each preview, render, seek, enable captions and download. Use ffprobe -v error -show_format -show_streams on the downloaded MP4 and compare audio and video lengths. Review the three topics with the author before making samples. From backend run .venv/Scripts/python showcase.py PROJECT_UUID on each approved 15–30 second export.
