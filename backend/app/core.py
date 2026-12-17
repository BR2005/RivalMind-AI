from datetime import UTC, date, datetime
from hashlib import sha256

from dateutil.relativedelta import relativedelta
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./rivalmind.db"
    demo_mode: bool = True
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    hindsight_url: str = ""
    hindsight_api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = ""
    tavily_api_key: str = ""
    max_search_calls: int = 30
    max_search_credits_per_job: int = 30
    max_pages: int = 24
    search_retries: int = 1
    search_cache_hours: int = 8
    request_timeout: int = 12
    max_concurrent_jobs: int = 2
    requests_per_minute: int = 180
    search_credit_usd: float | None = None
    input_million_usd: float | None = None
    output_million_usd: float | None = None
    memory_operation_usd: float | None = None

    @property
    def space(self):
        return "demo" if self.demo_mode else "live"


cfg = Settings()


def now():
    return datetime.now(UTC).isoformat(timespec="microseconds")


def today():
    return date.fromisoformat(now()[:10])


def digest(value):
    return sha256(value.encode()).hexdigest()


def month_range(start, end):
    cursor = start.replace(day=1)
    while cursor <= end:
        nxt = cursor + relativedelta(months=1)
        yield max(cursor, start), min(end, nxt - relativedelta(days=1))
        cursor = nxt


def period(spec):
    end = date(2026, 6, 30) if cfg.demo_mode else today()
    if spec.duration == "custom":
        return spec.start, spec.end
    if spec.duration == "30d":
        return end - relativedelta(days=29), end
    return end.replace(day=1) - relativedelta(months=int(spec.duration[:-1]) - 1), end


EMPTY = "No verified historical evidence available for this month."
DEMO_LABEL = "Demo Mode — Synthetic Data"
