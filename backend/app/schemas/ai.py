from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Language = Literal["kk", "ru", "en"]


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=50, max_length=6000)
    count: int = Field(default=3, ge=1, le=10)
    language: Language = "kk"

    @field_validator("text", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class GeneratedQuestion(BaseModel):
    text: str = Field(..., min_length=3, max_length=500)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_index: int = Field(..., ge=0)

    @field_validator("text", mode="before")
    @classmethod
    def strip_question_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("options")
    @classmethod
    def validate_options_non_empty(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value]
        if any(not item for item in cleaned):
            raise ValueError("Жауап нұсқалары бос болмауы керек")
        return cleaned

    @model_validator(mode="after")
    def validate_correct_index(self) -> "GeneratedQuestion":
        if self.correct_index >= len(self.options):
            raise ValueError(
                "correct_index жауап нұсқаларының санынан аспауы керек"
            )
        return self


class LLMQuestionList(BaseModel):
    questions: list[GeneratedQuestion] = Field(..., min_length=1, max_length=10)


class GenerateResponse(BaseModel):
    source: Literal["ai", "fallback"]
    model: Optional[str] = None
    warning: Optional[str] = None
    prompt_version: str
    questions: list[GeneratedQuestion]
