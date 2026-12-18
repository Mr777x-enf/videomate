from contextlib import asynccontextmanager
from uuid import UUID
from typing import Literal, Annotated
import os, json
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from .config import ROOT, safe, VOICES
from .database import session
from .models import Project, Job
from .schemas import Brief, Edit, Voice, validate_board
from .services import job_manager as jobs, voiceover
from .services.storyboard import Problem
from starlette.background import BackgroundTask


@asynccontextmanager
async def lifespan(app):
    jobs.recover()
    yield


app = FastAPI(title="ReelCraft AI", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Range"],
)
DB = Annotated[Session, Depends(session)]


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse(
        {"detail": "Database unavailable. Check settings and migrations."}, 503
    )


@app.exception_handler(Problem)
async def provider_error(request, exc):
    return JSONResponse({"detail": str(exc)}, 502)


def get(db, pid, lock=False):
    p = db.get(Project, pid, with_for_update=lock)
    if not p:
        raise HTTPException(404, "Project not found")
    if lock and p.status == "running":
        raise HTTPException(409, "Project already processing")
    return p


def scene(p, sid):
    for s in p.scenes:
        if s.id == sid:
            return s
    raise HTTPException(404, "Scene not found")


def data(row):
    return {c.name: getattr(row, c.name) for c in row.__table__.columns}


def detail(p):
    return dict(
        **data(p),
        scenes=[data(s) for s in p.scenes],
        job=data(p.jobs[0]) if p.jobs else None,
    )


def enqueue(db, p, kind, sid=None, provider="pollinations", cinematic=True):
    p.status = "running"
    j = Job(
        project_id=p.id,
        job_type=kind,
        current_stage={
            "script": "Generating script",
            "assets": "Generating visuals & voiceover",
            "visual": "Replacing footage",
            "render": "Rendering MP4",
        }[kind],
    )
    db.add(j)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Job already running")
    result = data(j)
    jobs.pool.submit(jobs.work, j.id, sid, provider, cinematic)
    return result


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
def index() -> dict[str, str]:
    return {"service": "VideoMate API", "health": "/api/health", "voices": "/api/voices"}


@app.get("/api/health")
def health(db: DB) -> dict[str, str]:
    db.execute(text("select 1"))
    return {"status": "ok"}


@app.get("/api/voices")
def voices() -> dict[str, str]:
    return VOICES


@app.post("/api/voices/preview")
async def preview(v: Voice):
    path, _ = await voiceover.speak(
        "Every story starts with a single idea. What will you create today?",
        v.narrator_voice,
    )
    file = safe(path)
    return FileResponse(file, background=BackgroundTask(file.unlink, missing_ok=True))


@app.post("/api/storyboards", status_code=202)
def create(b: Brief, db: DB) -> dict:
    p = Project(**b.model_dump(), title=b.topic[:70])
    db.add(p)
    db.flush()
    return enqueue(db, p, "script")


@app.get("/api/projects")
def history(db: DB) -> list[dict]:
    return [
        data(p) for p in db.scalars(select(Project).order_by(Project.created_at.desc()))
    ]


@app.get("/api/projects/{pid}")
def project(pid: UUID, db: DB) -> dict:
    return detail(get(db, pid))


@app.delete("/api/projects/{pid}", status_code=204)
def delete(pid: UUID, db: DB):
    db.delete(get(db, pid, True))
    db.commit()


@app.put("/api/projects/{pid}/scenes")
def edit(pid: UUID, b: Edit, db: DB) -> dict:
    p = get(db, pid, True)
    try:
        validate_board(b.scenes, p.scene_count)
    except ValueError:
        raise HTTPException(422, "Check scene count and order")
    for s, r in zip(p.scenes, b.scenes, strict=True):
        if p.narrator_voice != b.narrator_voice or s.narration != r.narration:
            s.audio_path = s.audio_duration = None
        if (
            s.visual_prompt != r.visual_prompt
            or s.stock_search_query != r.stock_search_query
        ):
            s.visual_path = s.visual_source_url = s.visual_creator = None
        for k, v in r.model_dump().items():
            setattr(s, k, v)
        if not s.audio_path or not s.visual_path:
            p.output_video_path = p.duration = None
    p.narrator_voice = b.narrator_voice
    p.status = "ready" if p.output_video_path else "draft"
    db.commit()
    return detail(p)


@app.post("/api/projects/{pid}/scenes/{sid}/regenerate", status_code=202)
def replace(
    pid: UUID,
    sid: UUID,
    db: DB,
    provider: Literal["pollinations", "pexels"] = "pollinations",
) -> dict:
    p = get(db, pid, True)
    scene(p, sid)
    return enqueue(db, p, "visual", sid, provider)


@app.post("/api/projects/{pid}/assets", status_code=202)
def assets(
    pid: UUID, db: DB, provider: Literal["pollinations", "pexels"] = "pollinations"
) -> dict:
    p = get(db, pid, True)
    if not p.scenes:
        raise HTTPException(409, "Generate storyboard first")
    return enqueue(db, p, "assets", provider=provider)


@app.post("/api/projects/{pid}/render", status_code=202)
def render(pid: UUID, db: DB, cinematic: bool = True) -> dict:
    p = get(db, pid, True)
    if not p.scenes or any(not s.audio_path or not s.visual_path for s in p.scenes):
        raise HTTPException(409, "Generate missing assets first")
    return enqueue(db, p, "render", cinematic=cinematic)


@app.get("/api/jobs/{jid}")
def status(jid: UUID, db: DB) -> dict:
    j = db.get(Job, jid)
    if not j:
        raise HTTPException(404, "Job not found")
    return data(j)


def file(path, filename=None):
    if not path or not safe(path).is_file():
        raise HTTPException(404, "Media unavailable")
    return FileResponse(safe(path), filename=filename)


@app.get("/api/projects/{pid}/scenes/{sid}/{kind}")
def asset(pid: UUID, sid: UUID, kind: Literal["audio", "visual"], db: DB):
    s = scene(get(db, pid), sid)
    return file(s.audio_path if kind == "audio" else s.visual_path)


@app.get("/api/projects/{pid}/video")
def video(pid: UUID, db: DB):
    return file(get(db, pid).output_video_path)


@app.get("/api/projects/{pid}/download")
def download(pid: UUID, db: DB):
    return file(get(db, pid).output_video_path, f"reel-{pid}.mp4")


samples = ROOT.parent / "samples"


@app.get("/api/gallery")
def gallery() -> list[dict]:
    return [json.loads(f.read_text(encoding="utf8")) for f in samples.glob("*.json")]


@app.get("/api/gallery/{pid}/{kind}")
def sample(pid: UUID, kind: Literal["mp4", "jpg", "vtt"]):
    path = samples / f"{pid}.{kind}"
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path)


def subtitles(scenes):
    from html import escape

    def timestamp(t):
        ms = round(t * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"

    start = 0
    lines = ["WEBVTT", ""]
    for s in scenes:
        end = start + (s.audio_duration or 0)
        lines.extend(
            [
                f"{timestamp(start)} --> {timestamp(end)}",
                escape(" ".join(s.narration.split())),
                "",
            ]
        )
        start = end
    return "\n".join(lines)


@app.get("/api/projects/{pid}/captions")
def captions(pid: UUID, db: DB):
    from fastapi import Response

    return Response(subtitles(get(db, pid).scenes), media_type="text/vtt")


@app.get("/api/projects/{pid}/narration")
def narration(pid: UUID, db: DB):
    from .services.renderer import narration_file

    project = get(db, pid)
    if not project.output_video_path:
        raise HTTPException(404, "Render the project first")
    return FileResponse(narration_file(project), media_type="audio/wav")
