from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class UrlRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: str = Field(min_length=4, max_length=4096)


class Feedback(BaseModel):
    prediction_id: int = Field(ge=1)
    verdict: Literal["correct", "incorrect"]
