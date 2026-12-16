from pydantic import BaseModel, ConfigDict, Field, field_validator, TypeAdapter
from typing import Literal
from .config import VOICES


class Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Voice(Form):
    narrator_voice: str = "en-US-GuyNeural"

    @field_validator("narrator_voice")
    @classmethod
    def known(cls, v):
        if v not in VOICES:
            raise ValueError("Unknown narrator")
        return v


class Brief(Voice):
    topic: str = Field(min_length=2, max_length=500)
    scene_count: int = Field(default=3, ge=3, le=5)
    orientation: Literal["portrait", "landscape"] = "portrait"
    visual_style: str = Field(default="Cinematic", max_length=80)


class SceneText(Form):
    scene_number: int = Field(ge=1, le=5)
    narration: str = Field(min_length=1, max_length=220)
    visual_prompt: str = Field(min_length=1, max_length=500)
    stock_search_query: str = Field(min_length=1, max_length=90)


class Edit(Voice):
    scenes: list[SceneText] = Field(min_length=3, max_length=5)


def validate_board(data, n):
    rows = TypeAdapter(list[SceneText]).validate_python(data)
    if [r.scene_number for r in rows] != list(range(1, n + 1)):
        raise ValueError("Incorrect scene sequence")
    return rows
