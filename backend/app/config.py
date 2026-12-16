import os, shutil
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DB = os.environ["DATABASE_URL"]
STORE = Path(os.getenv("REEL_STORAGE", ROOT / "storage")).resolve()
for name in ("audio", "visuals", "outputs", "temp"):
    (STORE / name).mkdir(parents=True, exist_ok=True)


def safe(path):
    p = (STORE / path).resolve()
    if not p.is_relative_to(STORE):
        raise ValueError("Invalid media path")
    return p


def binaries():
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        import static_ffmpeg

        static_ffmpeg.add_paths()
    os.environ["FFMPEG_BINARY"] = "ffmpeg"


FPS = int(os.getenv("RENDER_FPS", "24"))
VOICES = {
    "en-US-GuyNeural": "American Â· Guy",
    "en-US-AriaNeural": "American Â· Aria",
    "en-GB-OliverNeural": "British Â· Oliver",
    "en-GB-HollieNeural": "British Â· Hollie",
    "en-IN-PrabhatNeural": "Indian Â· Prabhat",
    "en-IN-NeerjaNeural": "Indian Â· Neerja",
}
