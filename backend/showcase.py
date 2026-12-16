"""Export a reviewed project after topic approval."""

import json, shutil, subprocess, sys
from uuid import UUID
from app.database import Session
from app.models import Project
from app.main import samples, subtitles
from app.config import safe, binaries
from app.services.renderer import probe

binaries()
with Session() as db:
    p = db.get(Project, UUID(sys.argv[1]))
    if not p or not p.output_video_path:
        sys.exit("Select a rendered project")
    src = safe(p.output_video_path)
    tracks, duration = probe(src)
    if (
        not 15 <= duration <= 30
        or tracks["video"]["r_frame_rate"] != "24/1"
        or "audio" not in tracks
    ):
        sys.exit("Check sample duration, FPS and audio")
    folder = samples / str(p.id)
    if any(
        folder.with_suffix(ext).exists() for ext in (".mp4", ".json", ".jpg", ".vtt")
    ):
        sys.exit("Already exported")
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-ss",
            "1",
            "-i",
            str(src),
            "-frames:v",
            "1",
            str(folder.with_suffix(".jpg")),
        ],
        check=True,
    )
    shutil.copyfile(src, folder.with_suffix(".mp4"))
    folder.with_suffix(".vtt").write_text(subtitles(p.scenes), encoding="utf8")
    folder.with_suffix(".json").write_text(
        json.dumps(
            dict(
                id=str(p.id),
                title=p.title,
                topic=p.topic,
                duration=duration,
                credits=[
                    dict(creator=s.visual_creator, url=s.visual_source_url)
                    for s in p.scenes
                ],
            ),
            indent=2,
        ),
        encoding="utf8",
    )
