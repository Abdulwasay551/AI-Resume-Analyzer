from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database.db import Base


class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(36), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    resumes = relationship("Resume", back_populates="session", cascade="all, delete-orphan")


class Resume(Base):
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(36), ForeignKey("sessions.session_id"), nullable=False)
    filename = Column(String(255), nullable=False)  # Stored filename
    original_name = Column(String(255), nullable=False)  # Original upload name
    upload_date = Column(DateTime, default=datetime.utcnow)
    parsed_text = Column(Text)
    analysis_json = Column(JSON)  # Stores full analysis from Ollama
    
    # Relationships
    session = relationship("Session", back_populates="resumes")
    matches = relationship("Match", back_populates="resume", cascade="all, delete-orphan")


class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255))
    seniority = Column(String(50))  # Entry, Mid, Senior, Lead, etc.
    description = Column(Text, nullable=False)
    requirements_json = Column(JSON)  # Structured requirements
    is_active = Column(Boolean, default=True)
    is_custom = Column(Boolean, default=False)  # True for user-added jobs
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    matches = relationship("Match", back_populates="job", cascade="all, delete-orphan")


class Match(Base):
    __tablename__ = "matches"
    
    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    
    # Score breakdown
    overall_score = Column(Float, nullable=False)
    skill_score = Column(Float)
    experience_score = Column(Float)
    education_score = Column(Float)
    semantic_score = Column(Float)
    
    # Detailed analysis
    matched_skills = Column(JSON)  # List of matching skills
    missing_skills = Column(JSON)  # List of skills candidate lacks
    analysis_text = Column(Text)  # Human-readable analysis
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    resume = relationship("Resume", back_populates="matches")
    job = relationship("Job", back_populates="matches")
