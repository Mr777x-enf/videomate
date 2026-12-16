import subprocess, json, tempfile, uuid
from ..config import STORE, safe, binaries, FPS
from .storyboard import Problem


def probe(path):
    binaries()
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ],
            timeout=20,
            stderr=subprocess.DEVNULL,
        )
    )
    return {s["codec_type"]: s for s in data["streams"]}, float(
        data["format"]["duration"]
    )


def render(project, tick):
    binaries()
    from moviepy import VideoFileClip, AudioFileClip, vfx
    from contextlib import ExitStack

    w, h = (720, 1280) if project.orientation == "portrait" else (1280, 720)
    name = "outputs/" + uuid.uuid4().hex + ".mp4"
    with tempfile.TemporaryDirectory(dir=STORE / "temp") as d:
        segments = []
        total = 0
        for i, s in enumerate(project.scenes):
            with ExitStack() as stack:
                audio = stack.enter_context(AudioFileClip(str(safe(s.audio_path))))
                path = safe(s.visual_path)
                if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    from .stills import motion

                    clip = stack.enter_context(
                        motion(path, w, h, audio.duration, i % 2)
                    )
                else:
                    clip = stack.enter_context(VideoFileClip(str(path), audio=False))
                    scale = max(w / clip.w, h / clip.h)
                    clip = clip.resized((round(clip.w * scale), round(clip.h * scale)))
                    clip = clip.cropped(
                        x_center=clip.w / 2, y_center=clip.h / 2, width=w, height=h
                    )
                    clip = clip.with_effects([vfx.Loop(duration=audio.duration)])
                clip = clip.with_effects(
                    [vfx.FadeIn(0.18), vfx.FadeOut(0.18)]
                ).with_audio(audio)
                target = f"{d}/{i}.mp4"
                clip.write_videofile(
                    target,
                    codec="libx264",
                    fps=FPS,
                    audio_codec="aac",
                    preset="veryfast",
                    threads=2,
                    temp_audiofile=f"{d}/{i}.m4a",
                    logger=None,
                    ffmpeg_params=["-pix_fmt", "yuv420p"],
                )
                total += audio.duration
                segments.append(f"file '{i}.mp4'")
            tick(i + 1)
        (__import__("pathlib").Path(d) / "clips.txt").write_text("\n".join(segments))
        output = __import__("pathlib").Path(d) / "out.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-i",
                "clips.txt",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-threads",
                "2",
                "-r",
                str(FPS),
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                "out.mp4",
            ],
            cwd=d,
            check=True,
            timeout=360,
        )
        tracks, duration = probe(output)
        v = tracks["video"]
        if (
            v["codec_name"],
            v["width"],
            v["height"],
            v["pix_fmt"],
            v["r_frame_rate"],
            tracks["audio"]["codec_name"],
        ) != ("h264", w, h, "yuv420p", f"{FPS}/1", "aac") or abs(
            duration - total
        ) > 0.45:
            raise Problem("Output failed media validation.")
        output.replace(safe(name))
        return name, duration
