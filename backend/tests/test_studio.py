import pytest, subprocess, time
from fastapi.testclient import TestClient
from app.main import app, jobs
from app.services import storyboard, renderer, visuals, voiceover
from app.schemas import SceneText, validate_board, Brief
from app.config import safe, binaries
from types import SimpleNamespace as NS


def board(n):
    return [
        SceneText(
            scene_number=i,
            narration="A spoken line",
            visual_prompt="Sunrise",
            stock_search_query="mountains",
        )
        for i in range(1, n + 1)
    ]


@pytest.mark.parametrize("n", [3, 4, 5])
def test_sequence(n):
    assert len(validate_board(board(n), n)) == n
    with pytest.raises(ValueError):
        validate_board(board(n)[::-1], n)
    with pytest.raises(ValueError):
        validate_board([], n)


def test_missing():
    with pytest.raises(storyboard.Problem):
        storyboard.generate(Brief(topic="rain"))
    with pytest.raises(storyboard.Problem):
        visuals.fetch(None, "portrait", set())


@pytest.mark.parametrize("code", [429, 404, 503])
def test_provider(monkeypatch, code):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(time, "sleep", lambda _: None)
    from contextlib import nullcontext

    def fail(**kw):
        raise storyboard.errors.APIError(code, {"message": "test"})

    monkeypatch.setattr(
        storyboard.genai,
        "Client",
        lambda **kw: nullcontext(NS(models=NS(generate_content=fail))),
    )
    with pytest.raises(storyboard.Problem):
        storyboard.generate(Brief(topic="rain"))


def test_flow(monkeypatch):
    binaries()

    def ff(*args):
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", *args],
            check=True,
        )

    ff("testsrc2=size=320x180:duration=0.4", str(safe("visuals/t.mp4")))
    ff("sine=duration=0.72", str(safe("audio/t.mp3")))

    async def speech(*args):
        return "audio/t.mp3", 0.72

    monkeypatch.setattr(voiceover, "speak", speech)
    monkeypatch.setattr(
        visuals, "fetch", lambda *args: ("visuals/t.mp4", "https://pexels.com", "Test")
    )
    monkeypatch.setattr(storyboard, "generate", lambda b: board(b.scene_count))
    tasks = []
    monkeypatch.setattr(
        jobs.pool, "submit", lambda fn, *args: tasks.append(lambda: fn(*args))
    )
    with TestClient(app) as c:
        assert c.get("/api/health").status_code == 200
        assert len(c.get("/api/voices").json()) == 6
        for invalid in [
            {"topic": "  "},
            {"topic": "river", "scene_count": 6},
            {"topic": "sky", "narrator_voice": "bad"},
        ]:
            assert c.post("/api/storyboards", json=invalid).status_code == 422

        def run(response):
            assert response.status_code == 202, response.text
            url = "/api/jobs/" + response.json()["id"]
            assert c.get(url).json()["progress"] == 0
            tasks.pop()()
            result = c.get(url).json()
            assert result["progress"] == 100, result

        r = c.post(
            "/api/storyboards", json={"topic": "river", "orientation": "landscape"}
        )
        path = "/api/projects/" + r.json()["project_id"]
        run(r)
        assert len(c.get(path).json()["scenes"]) == 3
        run(c.post(path + "/assets?provider=pexels"))
        from app.services import pollinations
        from PIL import Image
        import io, httpx
        from contextlib import nullcontext

        image = io.BytesIO()
        Image.new("RGB", (640, 360)).save(image, "PNG")
        monkeypatch.setenv("POLLINATIONS_API_KEY", "test")
        monkeypatch.setenv("POLLINATIONS_FREE_CREDITS_ONLY", "true")

        def stream(method, url, params, **kwargs):
            assert params["width"] > params["height"]
            assert "Sunrise" in url
            return nullcontext(
                httpx.Response(
                    200, content=image.getvalue(), headers={"content-type": "image/png"}
                )
            )

        monkeypatch.setattr(pollinations.httpx, "stream", stream)
        before = c.get(path).json()["scenes"]
        run(c.post(path + "/scenes/" + before[0]["id"] + "/regenerate?provider=pollinations"))
        after = c.get(path).json()["scenes"]
        assert after[0]["visual_path"].endswith(".jpg")
        assert after[0]["audio_path"] == before[0]["audio_path"]
        assert after[1] == before[1]
        run(c.post(path + "/assets?provider=pexels"))
        converted = c.get(path).json()["scenes"]
        assert all(s["visual_path"].endswith(".mp4") for s in converted)
        assert converted[0]["audio_path"] == before[0]["audio_path"]
        assert converted[1:] == before[1:]
        rows = board(3)
        rows[0].narration = "An edit"
        result = c.put(
            path + "/scenes", json={"scenes": [s.model_dump() for s in rows]}
        ).json()
        assert (
            not result["scenes"][0]["audio_path"] and result["scenes"][1]["audio_path"]
        )
        assert c.post(path + "/render").status_code == 409
        run(c.post(path + "/assets?provider=pexels"))
        r = c.post(path + "/render")
        assert c.post(path + "/render").status_code == 409
        jobs.recover()
        tasks.clear()
        assert c.get(path).json()["status"] == "failed"
        run(c.post(path + "/render"))
        p = c.get(path).json()
        streams, duration = renderer.probe(safe(p["output_video_path"]))
        assert (
            abs(duration - 2.16) < 0.32
            and abs(
                float(streams["audio"]["duration"])
                - float(streams["video"]["duration"])
            )
            < 0.15
        )
        assert (
            c.get(path + "/video", headers={"Range": "bytes=0-20"}).status_code == 206
        )
        assert "attachment" in c.get(path + "/download").headers["content-disposition"]
        assert c.delete(path).status_code == 204
        assert c.get(path).status_code == 404


def test_motion(tmp_path):
    from app.services.stills import motion
    from PIL import Image
    import numpy as np

    path = tmp_path / "test.jpg"
    Image.linear_gradient("L").save(path)
    with motion(path, 180, 320, 2.379) as clip:
        assert clip.duration == 2.379
        assert clip.get_frame(0).shape == (320, 180, 3)
        assert not np.array_equal(clip.get_frame(0), clip.get_frame(2))


@pytest.mark.parametrize("code", [401, 402, 429, 503])
def test_image_error(monkeypatch, code):
    from app.services import pollinations
    import httpx
    from contextlib import nullcontext

    monkeypatch.setenv("POLLINATIONS_API_KEY", "test")
    monkeypatch.setenv("POLLINATIONS_FREE_CREDITS_ONLY", "true")
    monkeypatch.setattr(
        httpx, "stream", lambda *a, **kw: nullcontext(httpx.Response(code))
    )
    with pytest.raises(storyboard.Problem):
        pollinations.generate(
            board(3)[0], NS(orientation="portrait", visual_style="Film")
        )
