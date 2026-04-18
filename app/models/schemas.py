from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ResumeAnalysis(BaseModel):
    """Schema for resume analysis results"""
    skills: List[str] = Field(default_factory=list)
    experience_years: Optional[int] = None
    job_titles: List[str] = Field(default_factory=list)
    education: Optional[dict] = None
    contact: Optional[dict] = None
    ats_score: Optional[int] = None
    ats_issues: List[str] = Field(default_factory=list)
    suggestions: List[dict] = Field(default_factory=list)
    overall_score: Optional[float] = None


class JobRequirements(BaseModel):
    """Schema for job requirements"""
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    min_experience_years: Optional[int] = None
    max_experience_years: Optional[int] = None
    education_level: Optional[str] = None
    education_field: Optional[str] = None


class MatchResult(BaseModel):
    """Schema for job matching results"""
    job_id: int
    job_title: str
    company: Optional[str]
    overall_score: float
    skill_score: float
    experience_score: float
    education_score: float
    semantic_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    analysis_text: str


class ResumeUploadResponse(BaseModel):
    """Schema for upload response"""
    resume_id: int
    filename: str
    status: str
    message: Optional[str] = None


class ResumeListItem(BaseModel):
    """Schema for resume list items"""
    id: int
    original_name: str
    upload_date: datetime
    overall_score: Optional[float] = None
    
    class Config:
        from_attributes = True
