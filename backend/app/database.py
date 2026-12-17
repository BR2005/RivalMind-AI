from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import (
    JSON,
    Boolean,
    ForeignKey,
    String,
    UniqueConstraint,
    create_engine,
    event,
    select,
)
from sqlalchemy.orm import DeclarativeBase, mapped_column, relationship, sessionmaker

from .core import cfg, now

sqlite = cfg.database_url.startswith("sqlite")
engine = create_engine(
    cfg.database_url, connect_args={"check_same_thread": False, "timeout": 30} if sqlite else {}
)
if sqlite:

    @event.listens_for(engine, "connect")
    def configure(db, _):
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")


Session = sessionmaker(engine, expire_on_commit=False)


def session():
    with Session() as s:
        yield s
        s.commit()


def fk(name, nullable=False):
    return mapped_column(ForeignKey(name + ".id", ondelete="CASCADE"), index=True, nullable=nullable)


def field(size=140, default=""):
    return mapped_column(String(size), nullable=False, default=default)


class Base(DeclarativeBase):
    id = mapped_column(String(36), primary_key=True, default=lambda: uuid4().hex)
    created = mapped_column(String(40), index=True, default=now)
    data = mapped_column(JSON, default=dict, nullable=False)


class Workspace(Base):
    __tablename__ = "workspaces"
    companies = relationship("Competitor", passive_deletes=True)


class Scoped(Base):
    __abstract__ = True
    workspace = fk("workspaces")


class CompanyProfile(Scoped):
    __tablename__ = "company_profiles"
    __table_args__ = (UniqueConstraint("workspace"),)


class Competitor(Scoped):
    __tablename__ = "competitors"
    name = field()
    website = field(2048)
    identity = field(256)
    __table_args__ = (UniqueConstraint("workspace", "identity"),)
    events = relationship("Event", passive_deletes=True)


class Owned(Scoped):
    __abstract__ = True
    company_id = fk("competitors")


class ResearchJob(Scoped):
    __tablename__ = "research_jobs"
    company_id = fk("competitors", True)
    status = field()
    stage = field()
    error = field(500)
    finished = field()


class ResearchSource(Owned):
    __tablename__ = "research_sources"
    platform = field()
    url = field(2048)
    status = field()
    job_id = fk("research_jobs", True)


class WebSnapshot(Owned):
    __tablename__ = "web_snapshots"
    url = field(2048)
    content_hash = field()


class Event(Owned):
    __tablename__ = "events"
    published = mapped_column(String(10), index=True)
    title = field(500)
    category = field()
    kind = field()
    content_hash = field()
    verified = mapped_column(Boolean, default=False)
    sources = relationship("EventSource", order_by="EventSource.created", passive_deletes=True)
    __table_args__ = (UniqueConstraint("company_id", "content_hash"),)


class EventSource(Scoped):
    __tablename__ = "event_sources"
    event_id = fk("events")
    url = field(2048)
    fingerprint = field()
    __table_args__ = (UniqueConstraint("event_id", "fingerprint"),)


class MemoryReference(Owned):
    __tablename__ = "memory_references"
    bank = field()
    operation = field()
    status = field()
    document = field()


class Prediction(Owned):
    __tablename__ = "predictions"
    issued = field()
    deadline = field()
    signature = field()
    __table_args__ = (UniqueConstraint("company_id", "signature"),)
    outcomes = relationship(
        "PredictionOutcome", order_by="PredictionOutcome.created", passive_deletes=True
    )


class PredictionEvidence(Scoped):
    __tablename__ = "prediction_evidence"
    prediction_id = fk("predictions")
    event_id = fk("events")
    __table_args__ = (UniqueConstraint("prediction_id", "event_id"),)


class PredictionOutcome(Owned):
    __tablename__ = "prediction_outcomes"
    prediction_id = fk("predictions")
    status = field()
    observed = field()


class Recommendation(Owned):
    __tablename__ = "recommendations"


class FounderDecision(Owned):
    __tablename__ = "founder_decisions"
    recommendation_id = fk("recommendations")


class BusinessOutcome(Owned):
    __tablename__ = "business_outcomes"
    decision_id = fk("founder_decisions")


class MonitoringSchedule(Owned):
    __tablename__ = "monitoring_schedules"
    __table_args__ = (UniqueConstraint("company_id"),)


class Report(Owned):
    __tablename__ = "reports"
    job_id = fk("research_jobs", True)


class EvaluationRun(Owned):
    __tablename__ = "evaluation_runs"


class APIUsage(Scoped):
    __tablename__ = "api_usage"
    job_id = fk("research_jobs", True)
    provider = field()


class SearchCache(Scoped):
    __tablename__ = "search_cache"
    key = mapped_column(String(64), index=True)


def put(s, model, **values):
    row = model(workspace=cfg.space, **values)
    s.add(row)
    s.flush()
    return row


def rows(s, model, **filters):
    return list(
        s.scalars(select(model).filter_by(workspace=cfg.space, **filters).order_by(model.created))
    )


def get(s, model, id):
    item = s.scalar(select(model).filter_by(workspace=cfg.space, id=id))
    if not item:
        raise HTTPException(404, "Record not found in this workspace.")
    return item


def view(row):
    return {
        **row.data,
        **{
            k: getattr(row, k)
            for k in row.__table__.columns.keys()
            if k not in ("workspace", "data", "identity", "signature")
        },
    }


def evidence(row):
    return {**view(row), "sources": [view(x) for x in row.sources]}


def events(s, cid, start="", end="9999"):
    return [
        evidence(r)
        for r in s.scalars(
            select(Event)
            .filter_by(workspace=cfg.space, company_id=cid)
            .where(Event.published.between(start, end))
            .order_by(Event.published, Event.created)
        )
    ]


def profile(s):
    data = rows(s, CompanyProfile)
    return data[0].data if data else {}
