from . import pollinations
import os, asyncio, logging
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import func, select
from ..database import Session
from ..models import Project, Job, Scene
from ..schemas import Brief
from . import storyboard, visuals, voiceover, renderer

pool = ThreadPoolExecutor(max_workers=int(os.getenv("MAX_CONCURRENT_RENDERS", "1")))


def finish(db, j, p, error=None):
    j.status = "failed" if error else "done"
    j.error_message = error
    j.completed_at = func.now()
    if not error:
        j.progress = 100
    p.status = (
        "failed"
        if error
        else {
            "script": "draft",
            "assets": "review",
            "visual": "review",
            "render": "ready",
        }[j.job_type]
    )
    if not error and j.job_type == "render":
        j.current_stage = "Video ready"
    db.commit()


def recover():
    with Session() as db:
        for j in db.scalars(select(Job).where(Job.status == "running")).all():
            finish(
                db,
                j,
                db.get(Project, j.project_id),
                "Server restarted. Retry the interrupted step.",
            )


def work(jid, sid=None, provider="pollinations", cinematic=True):
    with Session() as db:
        j = db.get(Job, jid)
        p = db.get(Project, j.project_id)

        def tick(n):
            j.completed = n
            j.progress = int(n * 95 / p.scene_count)
            db.commit()

        try:
            if j.job_type == "script":
                rows = storyboard.generate(
                    Brief.model_validate(p, from_attributes=True)
                )
                p.scenes = [Scene(**r.model_dump()) for r in rows]
                j.completed = len(rows)
            elif j.job_type == "render":
                p.output_video_path, p.duration = renderer.render(p, tick, cinematic)
            else:
                used = {s.visual_source_url for s in p.scenes}
                for i, s in enumerate(p.scenes, 1):
                    if sid and s.id != sid:
                        continue
                    if not sid and not s.audio_path:
                        s.audio_path, s.audio_duration = asyncio.run(
                            voiceover.speak(s.narration, p.narrator_voice)
                        )
                        db.commit()
                    needs_video = provider == "pexels" and not (s.visual_path or "").endswith(".mp4")
                    if sid or not s.visual_path or needs_video:
                        s.visual_path, s.visual_source_url, s.visual_creator = (
                            pollinations.generate(s, p)
                            if provider == "pollinations"
                            else visuals.fetch(s, p.orientation, used)
                        )
                        used.add(s.visual_source_url)
                        p.output_video_path = p.duration = None
                    tick(1 if sid else i)
            finish(db, j, p)
        except Exception as e:
            db.rollback()
            logging.error("Job %s failed (%s)", jid, type(e).__name__)
            finish(
                db,
                j,
                p,
                str(e)
                if isinstance(e, storyboard.Problem)
                else "Processing failed. Verify media, network and configuration, then retry.",
            )
