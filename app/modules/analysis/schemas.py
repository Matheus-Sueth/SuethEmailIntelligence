from pydantic import BaseModel, ConfigDict, Field


class EmailAnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    category: str = Field(
        pattern="^(incident|project|request|informative|notification|administrative|ambiguous)$"
    )
    client_name: str | None = Field(default=None, min_length=1, max_length=255)
    needs_response: bool
    summary: str = Field(min_length=1, max_length=1200)
