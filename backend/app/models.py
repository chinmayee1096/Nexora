from datetime import datetime, timezone
from sqlalchemy import String, Text, Boolean, DateTime, ForeignKey, Integer, Float, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    profile: Mapped["CareerProfile"] = relationship(back_populates="user", cascade="all, delete-orphan", uselist=False)
    opportunities: Mapped[list["OpportunityProfile"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    documents: Mapped[list["Document"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class CareerProfile(Base):
    __tablename__ = "career_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    headline: Mapped[str] = mapped_column(String(200), default="")
    email: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(80), default="")
    location: Mapped[str] = mapped_column(String(160), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    links: Mapped[dict] = mapped_column(JSON, default=dict)
    user: Mapped[User] = relationship(back_populates="profile")
    education: Mapped[list["EducationRecord"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    skills: Mapped[list["SkillRecord"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    projects: Mapped[list["Project"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    experience: Mapped[list["WorkExperience"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    certifications: Mapped[list["Certification"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    achievements: Mapped[list["Achievement"]] = relationship(back_populates="profile", cascade="all, delete-orphan")

class CareerChild(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("career_profiles.id", ondelete="CASCADE"), index=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)

class EducationRecord(CareerChild):
    __tablename__ = "education_records"
    institution: Mapped[str] = mapped_column(String(200)); degree: Mapped[str] = mapped_column(String(200)); field: Mapped[str] = mapped_column(String(200), default="")
    start_date: Mapped[str] = mapped_column(String(40), default=""); end_date: Mapped[str] = mapped_column(String(40), default=""); details: Mapped[str] = mapped_column(Text, default="")
    profile: Mapped[CareerProfile] = relationship(back_populates="education")

class SkillRecord(CareerChild):
    __tablename__ = "skill_records"
    name: Mapped[str] = mapped_column(String(120), index=True); category: Mapped[str] = mapped_column(String(80), default="Technical"); level: Mapped[str] = mapped_column(String(40), default="Working")
    profile: Mapped[CareerProfile] = relationship(back_populates="skills")

class Project(CareerChild):
    __tablename__ = "projects"
    name: Mapped[str] = mapped_column(String(200)); description: Mapped[str] = mapped_column(Text, default=""); role: Mapped[str] = mapped_column(String(120), default=""); technologies: Mapped[str] = mapped_column(Text, default=""); url: Mapped[str] = mapped_column(String(500), default="")
    profile: Mapped[CareerProfile] = relationship(back_populates="projects")

class ProjectTechnology(Base):
    __tablename__ = "project_technologies"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)

class WorkExperience(CareerChild):
    __tablename__ = "work_experiences"
    company: Mapped[str] = mapped_column(String(200)); title: Mapped[str] = mapped_column(String(160)); start_date: Mapped[str] = mapped_column(String(40), default=""); end_date: Mapped[str] = mapped_column(String(40), default=""); description: Mapped[str] = mapped_column(Text, default="")
    profile: Mapped[CareerProfile] = relationship(back_populates="experience")

class Certification(CareerChild):
    __tablename__ = "certifications"
    name: Mapped[str] = mapped_column(String(200)); issuer: Mapped[str] = mapped_column(String(200), default=""); date: Mapped[str] = mapped_column(String(40), default=""); url: Mapped[str] = mapped_column(String(500), default="")
    profile: Mapped[CareerProfile] = relationship(back_populates="certifications")

class Achievement(CareerChild):
    __tablename__ = "achievements"
    title: Mapped[str] = mapped_column(String(200)); description: Mapped[str] = mapped_column(Text, default=""); date: Mapped[str] = mapped_column(String(40), default="")
    profile: Mapped[CareerProfile] = relationship(back_populates="achievements")

class OpportunityProfile(Base):
    __tablename__ = "opportunity_profiles"
    id: Mapped[int] = mapped_column(primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(180)); company: Mapped[str] = mapped_column(String(180), default=""); industry: Mapped[str] = mapped_column(String(120), default=""); level: Mapped[str] = mapped_column(String(80), default=""); description: Mapped[str] = mapped_column(Text, default="")
    user: Mapped[User] = relationship(back_populates="opportunities"); requirements: Mapped[list["JobRequirement"]] = relationship(cascade="all, delete-orphan")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class JobRequirement(Base):
    __tablename__ = "job_requirements"
    id: Mapped[int] = mapped_column(primary_key=True); opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunity_profiles.id", ondelete="CASCADE"), index=True)
    term: Mapped[str] = mapped_column(String(140)); kind: Mapped[str] = mapped_column(String(40)); matched: Mapped[bool] = mapped_column(Boolean, default=False)

class OpportunityMatch(Base):
    __tablename__ = "opportunity_matches"
    id: Mapped[int] = mapped_column(primary_key=True); opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunity_profiles.id", ondelete="CASCADE")); score: Mapped[float] = mapped_column(Float); results: Mapped[dict] = mapped_column(JSON, default=dict); created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class CareerEvidence(Base):
    __tablename__ = "career_evidence"
    id: Mapped[int] = mapped_column(primary_key=True); profile_id: Mapped[int] = mapped_column(ForeignKey("career_profiles.id", ondelete="CASCADE")); kind: Mapped[str] = mapped_column(String(50)); record_id: Mapped[int] = mapped_column(Integer); relates_to: Mapped[str] = mapped_column(String(50), default="")

class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True); opportunity_id: Mapped[int | None] = mapped_column(ForeignKey("opportunity_profiles.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200)); template: Mapped[str] = mapped_column(String(80), default="swiss"); document_type: Mapped[str] = mapped_column(String(60), default="resume"); config: Mapped[dict] = mapped_column(JSON, default=dict); content: Mapped[dict] = mapped_column(JSON, default=dict); updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    user: Mapped[User] = relationship(back_populates="documents"); sections: Mapped[list["DocumentSection"]] = relationship(cascade="all, delete-orphan"); versions: Mapped[list["DocumentVersion"]] = relationship(cascade="all, delete-orphan")

class DocumentSection(Base):
    __tablename__ = "document_sections"
    id: Mapped[int] = mapped_column(primary_key=True); document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True); title: Mapped[str] = mapped_column(String(120)); body: Mapped[str] = mapped_column(Text, default=""); position: Mapped[int] = mapped_column(Integer, default=0); visible: Mapped[bool] = mapped_column(Boolean, default=True)

class DocumentVersion(Base):
    __tablename__ = "document_versions"
    id: Mapped[int] = mapped_column(primary_key=True); document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True); snapshot: Mapped[dict] = mapped_column(JSON); label: Mapped[str] = mapped_column(String(120), default="Snapshot"); created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

class AISuggestion(Base):
    __tablename__ = "ai_suggestions"
    id: Mapped[int] = mapped_column(primary_key=True); user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True); kind: Mapped[str] = mapped_column(String(80)); original: Mapped[str] = mapped_column(Text); suggestion: Mapped[str] = mapped_column(Text); provider: Mapped[str] = mapped_column(String(60)); approved: Mapped[bool] = mapped_column(Boolean, default=False)

class ExportHistory(Base):
    __tablename__ = "export_history"
    id: Mapped[int] = mapped_column(primary_key=True); document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True); format: Mapped[str] = mapped_column(String(20)); status: Mapped[str] = mapped_column(String(40)); created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
