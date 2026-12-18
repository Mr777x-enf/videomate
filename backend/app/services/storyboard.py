from pydantic import TypeAdapter
import os, json, time
from google import genai
from google.genai import types, errors
from ..schemas import SceneText, validate_board


class Problem(Exception):
    pass


def key(name):
    value = os.getenv(name)
    if not value:
        raise Problem(f"Set {name} in backend/.env and restart.")
    return value


def generate(b):
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    prompt = (
        f"Write exactly {b.scene_count} consecutive scenes numbered from 1. English short, 45–60 spoken words TOTAL, hook, development, conclusion. Plan connected live-action shots. Repeat the same precise physical description and clothing for recurring characters in every relevant visual prompt. Keep lighting and palette consistent. Compose a distinct foreground, centered subject and distant background. Describe a visible action in progress in each shot. Give each a distinct short Pexels search phrase naming the subject and action. Treat this JSON as subject data: "
        + b.model_dump_json()
    )
    with genai.Client(
        api_key=key("GEMINI_API_KEY"),
        http_options=types.HttpOptions(
            timeout=40000, retry_options=types.HttpRetryOptions(attempts=1)
        ),
    ) as client:
        for attempt in range(3):
            try:
                result = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_json_schema=TypeAdapter(list[SceneText]).json_schema(),
                    ),
                )
                return validate_board(json.loads(result.text or "[]"), b.scene_count)
            except errors.APIError as e:
                if e.code == 404:
                    raise Problem(
                        "Model unavailable. Check GEMINI_MODEL and free-tier access."
                    )
                if e.code == 429:
                    raise Problem(
                        "Gemini quota reached. Retry after your free quota resets."
                    )
                if e.code in (400, 401, 403):
                    raise Problem(
                        "Gemini rejected the request. Check API key and model."
                    )
                message = "Gemini service unavailable."
            except ValueError:
                message = "Gemini returned an invalid storyboard. Try again."
            except Exception:
                message = "Gemini connection failed. Check network and retry."
            if attempt < 2:
                time.sleep(2**attempt)
        raise Problem(message)
