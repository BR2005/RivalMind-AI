"""Opt-in, read-only smoke test against the WordPress public newsroom."""

import os
from tempfile import TemporaryDirectory
from pathlib import Path


def main():
    with TemporaryDirectory() as temp:
        os.environ.update(
            DATABASE_URL="sqlite:///" + (Path(temp) / "smoke.db").as_posix(),
            DEMO_MODE="false",
            MAX_PAGES="7",
            REQUEST_TIMEOUT="8",
            TAVILY_API_KEY="",
            HINDSIGHT_URL="",
            GROQ_API_KEY="",
        )
        from backend.app.database import (
            Base,
            Session,
            engine,
            rows,
            ResearchJob,
            Event,
            ResearchSource,
        )
        from backend.app.orchestrator import new_job, initialize, run_job
        from backend.app.schemas import Research

        Base.metadata.create_all(engine)
        try:
            with Session() as s:
                initialize(s)
                job = new_job(
                    s,
                    Research(
                        name="WordPress",
                        website="https://wordpress.org/news/",
                        duration="12m",
                        sources=["Official website", "RSS"],
                    ),
                )
                s.commit()
                run_job(job.id)
                s.expire_all()
                job = rows(s, ResearchJob)[0]
                print(job.status, job.error)
                for r in rows(s, ResearchSource):
                    print(r.platform, r.status, r.url, r.data)
                items = rows(s, Event)
                print(len(items), "events")
                for e in items[:3]:
                    print(e.published, e.title.encode("ascii", "replace"))
                if not items:
                    raise SystemExit(1)
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
