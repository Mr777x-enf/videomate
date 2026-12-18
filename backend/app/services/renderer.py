import subprocess, json, tempfile, uuid
from pathlib import Path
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


def render(project, tick, cinematic=True):
    from .cinema import Timeline, soundtrack
    binaries()
    from moviepy import VideoFileClip, AudioFileClip, vfx
    from contextlib import ExitStack

    w, h = (720, 1280) if project.orientation == "portrait" else (1280, 720)
    name = "outputs/" + uuid.uuid4().hex + ".mp4"
    with tempfile.TemporaryDirectory(dir=STORE / "temp") as d:
        segments = []
        previous = None
        timelines = []
        total = 0
        frames_written = 0
        for i, s in enumerate(project.scenes):
            with ExitStack() as stack:
                audio = stack.enter_context(AudioFileClip(str(safe(s.audio_path))))
                path = safe(s.visual_path)
                timeline = Timeline(s, audio.duration, w, h) if cinematic else None
                timelines.append(timeline)
                if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    from .stills import motion

                    clip = stack.enter_context(
                        motion(path, w, h, audio.duration, i % 2, timeline)
                    )
                else:
                    clip = stack.enter_context(VideoFileClip(str(path), audio=False))
                    scale = max(w / clip.w, h / clip.h)
                    clip = clip.resized((round(clip.w * scale), round(clip.h * scale)))
                    clip = clip.cropped(
                        x_center=clip.w / 2, y_center=clip.h / 2, width=w, height=h
                    )
                    clip = clip.with_effects([vfx.Loop(duration=audio.duration)])
                if timeline:
                    source = clip
                    clip = timeline.decorate(source, previous)
                # Round the cumulative clock so partial frames never build up across cuts.
                total += s.audio_duration or audio.duration
                frame_count = max(1, round(total * FPS) - frames_written)
                frames_written += frame_count
                clip = clip.with_duration((frame_count + 1e-6) / FPS)
                target = f"{d}/{i}.mp4"
                clip.write_videofile(
                    target,
                    codec="libx264",
                    fps=FPS,
                    audio=False,
                    preset="veryfast",
                    threads=2,
                    logger=None,
                    ffmpeg_params=["-pix_fmt", "yuv420p"],
                )
                if timeline:
                    previous = source.get_frame(max(0, audio.duration - 1 / FPS)).copy()
                segments.append(f"file '{i}.mp4'")
            tick(i + 1)
        (Path(d) / "clips.txt").write_text("\n".join(segments))
        output = Path(d) / "out.mp4"
        master = Path(d) / "voice.wav"
        mix_voice(project.scenes, master)
        if cinematic:
            validate_audio(master, [s.audio_duration for s in project.scenes])
            soundtrack(master, timelines)
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-i",
                "clips.txt",
                "-i",
                str(master),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-threads",
                "2",
                "-r",
                str(FPS),
                "-c:a",
                "aac",
                "-profile:a",
                "aac_low",
                "-b:a",
                "160k",
                "-ac",
                "2",
                "-ar",
                "48000",
                "-disposition:a:0",
                "default",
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
        validate_audio(output, [s.audio_duration for s in project.scenes])
        master.replace(safe(name).with_suffix(".wav"))
        output.replace(safe(name))
        return name, duration


def validate_audio(path, durations=None):
    import numpy as np

    samples = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "-",
        ],
        timeout=60,
    )
    pcm = np.frombuffer(samples, dtype="<i2").astype(float)
    if durations:
        start = 0
        for i, length in enumerate(durations, 1):
            end = start + round(length * 16000)
            segment = pcm[start:end]
            if not segment.size or np.sqrt(np.mean(segment**2)) < 60:
                raise Problem(
                    f"Scene {i} has no audible narration. Regenerate its voiceover."
                )
            start = end
    if not pcm.size or np.max(np.abs(pcm)) < 100:
        raise Problem("The exported narration is silent. Regenerate the voiceover.")


def mix_voice(scenes, path):
    inputs = []
    filters = []
    for index, scene in enumerate(scenes):
        inputs.extend(["-i", str(safe(scene.audio_path))])
        filters.append(f"[{index}:a]aresample=48000,asetpts=N/SR/TB[a{index}]")
    labels = "".join(f"[a{i}]" for i in range(len(scenes)))
    filters.append(
        f"{labels}concat=n={len(scenes)}:v=0:a=1,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[voice]"
    )

    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[voice]",
            "-c:a",
            "pcm_s16le",
            "-ac",
            "1",
            "-ar",
            "48000",
            str(path),
        ],
        check=True,
        timeout=120,
    )


def narration_file(project):
    binaries()
    dst = safe(project.output_video_path).with_suffix(".wav")
    if not dst.exists():
        with tempfile.TemporaryDirectory(dir=STORE / "temp") as d:
            tmp = Path(d) / "voice.wav"
            mix_voice(project.scenes, tmp)
            validate_audio(tmp, [s.audio_duration for s in project.scenes])
            tmp.replace(dst)
    return dst
