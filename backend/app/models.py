from sqlalchemy import (
    Column,
    String,
    Float,
    Integer,
    DateTime,
    Uuid,
    ForeignKey,
    UniqueConstraint,
    Index,
    text,
    func,
)
from sqlalchemy.orm import declarative_base, relationship
from uuid import uuid4

Base = declarative_base()


class Record:
    id = Column(Uuid, primary_key=True, default=uuid4)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Project(Record, Base):
    __tablename__ = "projects"
    topic = Column(String, nullable=False)
    title = Column(String, nullable=False)
    scene_count = Column(Integer, nullable=False)
    narrator_voice = Column(String, nullable=False)
    orientation = Column(String, nullable=False)
    visual_style = Column(String)
    status = Column(String, default="draft", index=True)
    output_video_path = Column(String)
    duration = Column(Float)
    scenes = relationship(
        "Scene", order_by="Scene.scene_number", cascade="all, delete-orphan"
    )
    jobs = relationship(
        "Job", order_by="Job.created_at.desc()", cascade="all, delete-orphan"
    )


class Child(Record):
    project_id = Column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )


class Scene(Child, Base):
    __tablename__ = "scenes"
    __table_args__ = (UniqueConstraint("project_id", "scene_number"),)
    scene_number = Column(Integer, nullable=False)
    narration = Column(String, nullable=False)
    visual_prompt = Column(String, nullable=False)
    stock_search_query = Column(String, nullable=False)
    visual_path = Column(String)
    visual_source_url = Column(String)
    visual_creator = Column(String)
    audio_path = Column(String)
    audio_duration = Column(Float)


class Job(Child, Base):
    __tablename__ = "rendering_jobs"
    __table_args__ = (
        Index(
            "one_active",
            "project_id",
            unique=True,
            postgresql_where=text("status='running'"),
            sqlite_where=text("status='running'"),
        ),
    )
    job_type = Column(String, nullable=False)
    status = Column(String, default="running")
    progress = Column(Integer, default=0)
    completed = Column(Integer, default=0)
    current_stage = Column(String)
    error_message = Column(String)
    started_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime)
