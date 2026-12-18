# ReelCraft AI

A local, single-user React and FastAPI studio for producing narrated short videos. Editing separate scripts, voice tracks and footage normally requires switching tools. ReelCraft keeps the brief, editable scenes and render history together and lets you review narration and visuals before compiling an MP4.

**Current scope** Gemini storyboards, Edge narration, Pollinations images, optional Pexels footage and MP4 assembly. Cinematic rendering adds layered camera motion to stills, short dissolves, word highlights, weather effects and a synthesized score. Choose Simple for voice-only audio and no burned-in captions. New narration uses Edge word timing. Existing recordings use estimated timing. Re-render saved projects to apply the style without requesting new images. Pexels requires PEXELS_API_KEY and can replace existing images with footage.

## Run on Windows

Use Python 3.13, Node 24 with npm, Git and PostgreSQL with its bin directory on PATH. These are the tested runtime families. Start PostgreSQL, then from the repository root run

```powershell
Copy-Item backend/.env.example backend/.env -NoClobber
# Edit backend/.env in your editor before continuing.
.\scripts\setup.ps1
.\scripts\start.ps1
```

Skip the copy if the file exists. Use a local PostgreSQL account with database creation permission or pre-create reelcraft_ai. URL-encode password characters. Setup preserves existing environment files, installs dependencies and runs backend/bootstrap.py to create and migrate only reelcraft_ai. System FFmpeg and FFprobe take precedence. Otherwise static-ffmpeg downloads binaries on first use.

### Configuration

- DATABASE_URL uses postgresql+psycopg and the database name reelcraft_ai. Keep secrets in backend/.env only.
- Set GEMINI_API_KEY from [AI Studio](https://aistudio.google.com/apikey) using a project without billing. The assignment named 2.5 Flash. Access varies, so GEMINI_MODEL defaults to gemini-3.5-flash-lite, verified by generating three scenes. Do not assume all accounts have the same quota.
- Set POLLINATIONS_API_KEY from [Pollinations](https://enter.pollinations.ai/keys). Use free credits only. Verify account restrictions before setting POLLINATIONS_FREE_CREDITS_ONLY=true. This flag is an operator declaration and cannot enforce provider billing. From backend run .venv/Scripts/python check_image.py to test one [authenticated image request](https://github.com/pollinations/pollinations/blob/main/gen.pollinations.ai/src/docs/image-generation.md). Inspect storage/temp/pollinations-check.jpg. Restart FastAPI after changing settings. Regenerate visual replaces only the selected shot.
- Optional PEXELS_API_KEY comes from [Pexels](https://www.pexels.com/api/). Choose Pexels explicitly. Review creator links and retain credits with each export.
- Keep FRONTEND_ORIGIN=http://localhost:5173, RENDER_FPS=24 and MAX_CONCURRENT_RENDERS=1. The only frontend setting is VITE_API_BASE_URL=http://localhost:8000/api.

### Manual installation and launch

```powershell
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python bootstrap.py
.venv/Scripts/python -m alembic upgrade head
.venv/Scripts/python -c "from app.config import binaries; import subprocess; binaries(); [subprocess.run([x,'-version']) for x in ['ffmpeg','ffprobe']]"
.venv/Scripts/python -m uvicorn app.main:app --port 8000
# Second terminal from the repository root
cd frontend
npm ci
npm run dev
```

Open [Studio](http://localhost:5173) or [Swagger](http://localhost:8000/docs). Use one API process. Never expose the unauthenticated service to the internet.

## Workflow

```mermaid
flowchart LR
  React --> FastAPI --> PostgreSQL
  FastAPI --> Worker
  Worker --> Gemini
  Worker --> EdgeTTS
  Worker --> Pexels
  Worker --> MoviePy --> FFmpeg --> MP4
  Worker --> Pollinations
```

Choose 3–5 scenes, style, orientation and narrator. Generate a script, edit the shots and save. Generate assets, preview each and replace unsatisfactory visuals. Render and download from Studio or reopen via Projects. Captions are web tracks. The MP4 contains video and audio. Scene lengths follow speech, so shorten narration if the total exceeds 30 seconds.

## Source map

- frontend/src contains App.tsx, main.tsx and index.css. Vite and TypeScript configs live in frontend.
- backend/app contains config, database, models, schemas and routes in main.py. services contains storyboard, voiceover, visuals, stills, renderer and job_manager.
- backend/alembic/versions stores schema revisions. backend/storage holds audio, visuals, temp and outputs. backend/tests contains isolated tests.
- scripts contains setup, start and test PowerShell commands. samples holds approved MP4, JSON, WebVTT and JPEG sets exported with backend/showcase.py. docs contains the [architecture](docs/ARCHITECTURE.md), [API](docs/API.md), [schema](docs/DATABASE.md), [tests](docs/TESTING.md), [recording plan](docs/DEMO_WALKTHROUGH.md) and [interview notes](docs/INTERVIEW_PREPARATION.md).

## Testing and troubleshooting

Run .\scripts\test.ps1 from the root. On database errors check pg_isready and rerun bootstrap.py. On a 429 wait for free quota. For provider outages retry later. For silent previews verify the browser audio device and Edge access. Missing binaries may require allowing the initial download or installing both executables on PATH. Restart after .env changes. Deleting a history record leaves generated files on disk. No raw media is stored in PostgreSQL.
