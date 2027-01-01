from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


EmailCategory = Literal[
    "incident",
    "project",
    "request",
    "informative",
    "notification",
    "administrative",
    "ambiguous",
]


class EmailAnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    category: EmailCategory
    client_name: str | None = Field(default=None, min_length=1, max_length=255)
    needs_response: bool
    summary: str = Field(min_length=1, max_length=1200)
