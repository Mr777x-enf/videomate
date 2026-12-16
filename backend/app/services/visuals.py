import httpx, time, uuid
from urllib.parse import urlsplit
from .storyboard import Problem, key
from .renderer import probe
from ..config import safe


def fetch(s, orientation, used):
    headers = {"Authorization": key("PEXELS_API_KEY")}
    with httpx.Client(timeout=25) as client:
        for query in dict.fromkeys(
            [
                s.stock_search_query,
                " ".join(s.visual_prompt.split()[:5]),
                " ".join(s.stock_search_query.split()[:2]),
            ]
        ):
            for attempt in range(3):
                try:
                    r = client.get(
                        "https://api.pexels.com/videos/search",
                        params=dict(query=query, orientation=orientation, per_page=10),
                        headers=headers,
                    )
                    if r.status_code == 429:
                        raise Problem("Pexels quota reached. Retry later.")
                    if r.status_code in (401, 403):
                        raise Problem("Check PEXELS_API_KEY.")
                    r.raise_for_status()
                    videos = r.json()["videos"]
                    break
                except httpx.HTTPError:
                    if attempt == 2:
                        raise Problem("Pexels network failure. Retry.")
                    time.sleep(2**attempt)
            for video in sorted(
                videos, key=lambda v: v["duration"] < (s.audio_duration or 5)
            ):
                if video["url"] in used:
                    continue
                candidates = [
                    f
                    for f in video["video_files"]
                    if f.get("width")
                    and f.get("height")
                    and f["file_type"] == "video/mp4"
                    and (f["height"] > f["width"]) == (orientation == "portrait")
                ]
                if not candidates:
                    continue
                url = min(
                    candidates, key=lambda f: abs(min(f["height"], f["width"]) - 720)
                )["link"]
                parsed = urlsplit(url)
                if parsed.scheme != "https" or not (parsed.hostname or "").endswith(
                    ".pexels.com"
                ):
                    continue
                path = "visuals/" + uuid.uuid4().hex + ".mp4"
                try:
                    with (
                        client.stream("GET", url, follow_redirects=True) as response,
                        safe(path).open("wb") as out,
                    ):
                        response.raise_for_status()
                        for chunk in response.iter_bytes(65536):
                            if out.tell() + len(chunk) > 80000000:
                                raise ValueError()
                            out.write(chunk)
                    streams, duration = probe(safe(path))
                    if "video" not in streams or duration <= 0:
                        raise ValueError()
                    return path, video["url"], video["user"]["name"]
                except Exception:
                    safe(path).unlink(missing_ok=True)
    raise Problem("No usable Pexels match. Edit search keywords and retry.")
