# Validation log

Run .\scripts\test.ps1 from the root. The default temporary SQLite file is isolated. For PostgreSQL set TEST_DATABASE_URL to an isolated disposable database ending in _test using postgresql+psycopg, then run the same command. Never point this variable at the development database.

- Nine pytest cases passed on PostgreSQL 18 and separately on temporary SQLite. Cases cover ordered lists of 3–5 scenes, missing keys, simulated Gemini 404/429/503, validated inputs, voice list, CRUD, stale asset invalidation, job progress, duplicate rejection, interruption recovery, a real landscape render with fixture media, range playback, downloads and still-image motion. Provider returns are mocked in the workflow test. MoviePy emitted NumPy deprecation warnings.
- Alembic upgrade head applied to reelcraft_ai and a separate PostgreSQL test instance. Alembic check on the test instance reported no pending operations.
- npm install, npm run lint and npm run build passed. Both local servers responded over HTTP. Interactive browser testing remains outstanding.
- Live Gemini returned three scenes and later four after a 503 high-demand retry. The initial live four-scene API job failed, the subsequent direct service test passed.
- Edge returned an MP3 and the six catalog names were checked. Three moving gradient fixtures with the speech track produced 720x1280 H.264 at 24 fps with 13.416667 seconds of video and 13.403220 seconds of AAC. Peak signed PCM amplitude was 15003. This checks signal presence, not subjective voice quality.
- After Pollinations integration, 13 tests passed on temporary SQLite, including single-image replacement, mixed-media rendering and four provider failure codes. Lint and build passed again.
- Live prompt-to-download verification on PostgreSQL generated three scenes about the water cycle. Pollinations produced three distinct JPEGs. Edge audio durations were 6.000, 5.664 and 5.688 seconds. The final portrait MP4 measured 17.373 seconds at 24 fps. HTTP range returned 206 and the complete download matched the stored bytes.
- Browser playback and subjective audio review remain manual. Pexels was not tested live. The diagnostic project is excluded from the gallery.

Review the three topics with the author before making samples. From backend run .venv/Scripts/python showcase.py PROJECT_UUID on each approved 15?30 second export.
