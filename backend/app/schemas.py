from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .core import cfg, today

Name = Annotated[str, Field(min_length=1, max_length=110)]
Text = Annotated[str, Field(min_length=1, max_length=1600)]
Id = Annotated[str, Field(min_length=1, max_length=36)]


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_max_length=2000, allow_inf_nan=False
    )


class Profile(Input):
    name: Name
    website: str = ""
    industry: str = ""
    description: str = ""
    products: str = ""
    customers: str = ""
    pricing: str = ""
    market: str = ""
    objectives: str = ""
    budget: str = ""
    competitors: str = ""
    example: bool = False


SAMPLE = Profile(
    name="ISQUARE TECH SOLUTIONS",
    industry="AI and Cybersecurity",
    products="AI-powered security assessment platform",
    customers="SMEs",
    market="India",
    objectives="Customer acquisition and market expansion",
    example=True,
).model_dump()


class Company(Input):
    name: Name
    website: str = ""

    @field_validator("website")
    @classmethod
    def url(cls, v):
        if v:
            from .research.web import check_url

            check_url(v, resolve=False)
        return v


CHANNELS = ["Official website", "News", "Social", "RSS"]


class Research(Company):
    duration: Literal["30d", "3m", "6m", "12m", "custom"] = "6m"
    start: date | None = None
    end: date | None = None
    objective: Literal[
        "Complete competitive intelligence",
        "Upcoming product prediction",
        "Pricing intelligence",
        "Hiring intelligence",
        "Marketing strategy",
        "Technology intelligence",
        "Market expansion",
    ] = "Complete competitive intelligence"
    sources: list[Literal["Official website", "News", "Social", "RSS"]] = Field(
        default=CHANNELS, min_length=1, max_length=4
    )

    @model_validator(mode="after")
    def dates(self):
        if self.duration == "custom" and (
            not self.start
            or not self.end
            or self.start > self.end
            or (self.end - self.start).days > 366
            or self.end > (date(2026, 6, 30) if cfg.demo_mode else today())
        ):
            raise ValueError("Choose an ordered range up to one year ending by the workspace date.")
        return self


class Target(Input):
    company_id: Id


class Manual(Target):
    url: Text
    title: Name
    excerpt: Text
    published: date
    verified: bool = False


class Question(Target):
    query: Text
    start: date | None = None
    end: date | None = None


class Verify(Input):
    status: Literal[
        "Confirmed", "Partially confirmed", "Incorrect", "Unresolved", "Requires human review"
    ]
    event_ids: list[Id] = Field(min_length=1, max_length=20)
    reason: Text


class Decision(Input):
    recommendation_id: Id
    decision: Literal["Accepted", "Rejected", "Modified"]
    reason: Text
    implementation: Name
    feedback: str = ""


class Outcome(Input):
    decision_id: Id
    metric: Name
    baseline: float
    updated: float
    date_observed: date
    feedback: str = ""
    factors: str = ""


class Replay(Target):
    month: Annotated[int, Field(ge=1, le=12)] = 1
    memory: bool = True


class Schedule(Target):
    cadence: Literal["Daily", "Weekly", "Paused"]


class Scenario(Input):
    question: Name
    customers: int = Field(ge=0, le=100000000)
    price: float = Field(ge=0, le=1e9)
    churn: float = Field(ge=0, le=100)
    conversion: float = Field(ge=0, le=100)
    leads: int = Field(ge=0, le=100000000)
    budget: float = Field(ge=0, le=1e10)
    costs: float = Field(ge=0, le=1e10)


class Reset(Input):
    confirm: Literal[True]
