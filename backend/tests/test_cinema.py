import json
import subprocess
from types import SimpleNamespace

import numpy as np
from PIL import Image

from app.config import safe, binaries
from app.services import renderer
from app.services.cinema import Timeline, words
from app.services.stills import motion


def scene():
    return SimpleNamespace(
        audio_path="audio/cue.mp3",
        visual_path="visuals/cue.jpg",
        audio_duration=2.4,
        narration="Rain and lightning",
        visual_prompt="Rain",
    )


def test_timed_edits_and_fallback():
    s = scene()
    metadata = safe(s.audio_path).with_suffix(".jsonl")
    metadata.write_text(
        "\n".join(
            json.dumps(dict(type="WordBoundary", offset=offset, text=token))
            for offset, token in zip([2000000, 24000000, 51000000], s.narration.split())
        )
    )
    try:
        timeline = Timeline(s, 7.5, 180, 320)
        assert timeline.times == [0.2, 2.4, 5.1]
        assert timeline.flash == 5.1
        assert timeline.cuts == [0, 2.4, 5.1, 7.5]
        Image.linear_gradient("L").save(safe(s.visual_path))
        with motion(safe(s.visual_path), 180, 320, 7.5, False, timeline) as source:
            result = timeline.decorate(source, np.zeros((320, 180, 3), dtype=np.uint8))
            assert not result.get_frame(0).any()
            assert not np.array_equal(result.get_frame(0.5), source.get_frame(0.5))
            assert result.get_frame(5.1).mean() > source.get_frame(5.1).mean()
    finally:
        metadata.unlink()
    assert [token for _, token in words(s, 7.5)] == s.narration.split()


def test_portrait_still_export():
    binaries()
    s = scene()
    Image.linear_gradient("L").save(safe(s.visual_path))
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=2.4",
            str(safe(s.audio_path)),
        ],
        check=True,
    )
    project = SimpleNamespace(scenes=[s], orientation="portrait")
    name, duration = renderer.render(project, lambda n: None)
    streams, _ = renderer.probe(safe(name))
    assert streams["video"]["height"] == 1280
    assert abs(duration - 2.4) < 0.12
    assert safe(name).with_suffix(".wav").exists()
