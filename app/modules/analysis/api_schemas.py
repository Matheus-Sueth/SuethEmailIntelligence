import re

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CategoryDimensionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    label: str = Field(min_length=1, max_length=120)
    enabled: bool = True
    position: int = Field(default=0, ge=0, le=1000)


class ManualCategoryInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    value: str | None = Field(default=None, max_length=255)

    @field_validator("value", mode="before")
    @classmethod
    def empty_value_is_none(cls, value: str | None) -> str | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value


def validate_dimension_key(value: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,63}", value):
        raise ValueError("Dimension key must use lowercase letters, digits and underscores")
    return value
