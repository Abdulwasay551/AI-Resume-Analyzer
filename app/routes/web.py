from fastapi import APIRouter, Request, UploadFile, File, Form, Depends, HTTPException, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
import os
import uuid

from app.database.db import get_db
from app.models.models import Session, Resume, Job, Match
from app.services.resume_parser import resume_parser, ResumeParserError
from app.services.ollama_service import ollama_service
from app.services.matching_engine import matching_engine
from app.utils.helpers import generate_session_id, get_file_extension, is_allowed_file, generate_filename, format_date, truncate_text
from app.config import get_settings

settings = get_settings()
router = APIRouter()

# Configure Jinja2 templates with custom filters
templates = Jinja2Templates(directory="templates")
templates.env.filters['format_date'] = format_date
templates.env.filters['truncate'] = truncate_text


def get_session_id_from_cookie(request: Request) -> Optional[str]:
    """Get session ID from cookie"""
    return request.cookies.get("session_id")


def set_session_id_cookie(response: Response, session_id: str):
    """Set session ID in cookie"""
    response.set_cookie(
        key="session_id",
        value=session_id,
        max_age=settings.session_expiry_days * 24 * 60 * 60,
        httponly=True
    )


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page with upload interface"""
    session_id = get_session_id_from_cookie(request)
    return templates.TemplateResponse("index.html", {
        "request": request,
        "session_id": session_id
    })


@router.post("/upload")
async def upload_resumes(
    request: Request,
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Handle resume file uploads"""
    if not files:
        return JSONResponse(
            status_code=400,
            content={"error": "No files provided"}
        )
    
    # Get or create session
    session_id = get_session_id_from_cookie(request)
    if not session_id:
        session_id = generate_session_id()
        
        # Create session in database
        db_session = Session(session_id=session_id)
        db.add(db_session)
        await db.commit()
    
    uploaded_resumes = []
    errors = []
    
    # Create upload directory for this session
    upload_path = os.path.join(settings.upload_dir, session_id)
    os.makedirs(upload_path, exist_ok=True)
    
    for file in files:
        # Validate file
        if not is_allowed_file(file.filename):
            errors.append(f"{file.filename}: Invalid file type")
            continue
        
        # Generate unique filename
        unique_filename = generate_filename(file.filename, session_id)
        file_path = os.path.join(upload_path, unique_filename)
        
        try:
            # Save file
            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)
            
            # Parse resume
            try:
                parsed_text = await resume_parser.parse_resume(file_path)
            except ResumeParserError as e:
                errors.append(f"{file.filename}: {str(e)}")
                os.remove(file_path)  # Clean up
                continue
            
            # Analyze with Ollama
            try:
                analysis = await ollama_service.analyze_resume(parsed_text)
                ats_result = await ollama_service.score_ats_compatibility(parsed_text)
                suggestions = await ollama_service.get_improvement_suggestions(parsed_text, analysis)
                
                # Combine analysis
                analysis['ats_score'] = ats_result.get('score', 70)
                analysis['ats_issues'] = ats_result.get('issues', [])
                analysis['suggestions'] = suggestions
                
                # Calculate overall score
                overall_score = matching_engine.calculate_resume_score(analysis)
                analysis['overall_score'] = overall_score
                
            except Exception as e:
                print(f"Analysis error: {e}")
                analysis = {
                    "skills": [],
                    "experience_years": None,
                    "job_titles": [],
                    "education": None,
                    "contact": None,
                    "ats_score": 70,
                    "ats_issues": [],
                    "suggestions": [],
                    "overall_score": 50.0
                }
            
            # Save to database
            resume = Resume(
                session_id=session_id,
                filename=unique_filename,
                original_name=file.filename,
                parsed_text=parsed_text,
                analysis_json=analysis
            )
            db.add(resume)
            await db.commit()
            await db.refresh(resume)
            
            uploaded_resumes.append({
                "id": resume.id,
                "filename": file.filename,
                "status": "success"
            })
            
        except Exception as e:
            print(f"Upload error for {file.filename}: {e}")
            errors.append(f"{file.filename}: Upload failed")
            if os.path.exists(file_path):
                os.remove(file_path)
    
    # Prepare response
    response = JSONResponse(content={
        "session_id": session_id,
        "uploaded": uploaded_resumes,
        "errors": errors
    })
    
    # Set session cookie
    set_session_id_cookie(response, session_id)
    
    return response


@router.get("/dashboard/{session_id}", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Dashboard showing all uploaded resumes for a session"""
    # Get session resumes
    result = await db.execute(
        select(Resume).where(Resume.session_id == session_id).order_by(Resume.upload_date.desc())
    )
    resumes = result.scalars().all()
    
    # Add overall score to each resume
    resume_list = []
    for resume in resumes:
        resume_dict = {
            "id": resume.id,
            "original_name": resume.original_name,
            "upload_date": resume.upload_date,
            "overall_score": None
        }
        if resume.analysis_json:
            resume_dict["overall_score"] = resume.analysis_json.get("overall_score")
        resume_list.append(resume_dict)
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "session_id": session_id,
        "resumes": resume_list
    })


@router.get("/analysis/{resume_id}", response_class=HTMLResponse)
async def analysis(
    request: Request,
    resume_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Detailed analysis page for a single resume"""
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id)
    )
    resume = result.scalar_one_or_none()
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    analysis = resume.analysis_json or {}
    
    return templates.TemplateResponse("analysis.html", {
        "request": request,
        "session_id": resume.session_id,
        "resume": resume,
        "analysis": analysis
    })


@router.get("/jobs", response_class=HTMLResponse)
async def jobs_list(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """List all available jobs"""
    result = await db.execute(
        select(Job).where(Job.is_active == True).order_by(Job.created_at.desc())
    )
    jobs = result.scalars().all()
    
    session_id = get_session_id_from_cookie(request)
    
    return templates.TemplateResponse("jobs.html", {
        "request": request,
        "session_id": session_id,
        "jobs": jobs
    })


@router.get("/match/{resume_id}", response_class=HTMLResponse)
async def match_resumes_to_jobs(
    request: Request,
    resume_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Show job matches for a resume"""
    # Get resume
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id)
    )
    resume = result.scalar_one_or_none()
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    # Get all active jobs
    result = await db.execute(
        select(Job).where(Job.is_active == True)
    )
    jobs = result.scalars().all()
    
    print(f"Found {len(jobs)} active jobs in database for resume {resume_id}")
    
    # Calculate or retrieve matches
    matches = []
    errors_count = 0
    
    for job in jobs:
        try:
            # Check if match already exists
            result = await db.execute(
                select(Match).where(
                    Match.resume_id == resume_id,
                    Match.job_id == job.id
                )
            )
            existing_match = result.scalar_one_or_none()
            
            if existing_match:
                # Use existing match
                match_data = {
                    "job_id": job.id,
                    "job_title": job.title,
                    "company": job.company,
                    "seniority": job.seniority,
                    "overall_score": existing_match.overall_score,
                    "skill_score": existing_match.skill_score,
                    "experience_score": existing_match.experience_score,
                    "education_score": existing_match.education_score,
                    "semantic_score": existing_match.semantic_score,
                    "matched_skills": existing_match.matched_skills or [],
                    "missing_skills": existing_match.missing_skills or []
                }
            else:
                # Calculate new match
                match_result = await matching_engine.calculate_job_match(
                    resume.analysis_json or {},
                    job,
                    resume.parsed_text or "",
                    job.description
                )
                
                # Save match to database
                new_match = Match(
                    resume_id=resume_id,
                    job_id=job.id,
                    overall_score=match_result["overall_score"],
                    skill_score=match_result["skill_score"],
                    experience_score=match_result["experience_score"],
                    education_score=match_result["education_score"],
                    semantic_score=match_result["semantic_score"],
                    matched_skills=match_result["matched_skills"],
                    missing_skills=match_result["missing_skills"],
                    analysis_text=match_result["analysis_text"]
                )
                db.add(new_match)
                await db.commit()
                
                match_data = {
                    "job_id": job.id,
                    "job_title": job.title,
                    "company": job.company,
                    "seniority": job.seniority,
                    "overall_score": match_result["overall_score"],
                    "skill_score": match_result["skill_score"],
                    "experience_score": match_result["experience_score"],
                    "education_score": match_result["education_score"],
                    "semantic_score": match_result["semantic_score"],
                    "matched_skills": match_result["matched_skills"],
                    "missing_skills": match_result["missing_skills"]
                }
            
            matches.append(match_data)
            
        except Exception as e:
            errors_count += 1
            print(f"Error processing match for job {job.id} ({job.title}): {str(e)}")
            import traceback
            traceback.print_exc()
            continue
    
    print(f"Successfully generated {len(matches)} matches, {errors_count} errors")
    
    # Sort by overall score
    matches.sort(key=lambda x: x["overall_score"], reverse=True)
    
    return templates.TemplateResponse("matches.html", {
        "request": request,
        "session_id": resume.session_id,
        "resume": resume,
        "matches": matches
    })


@router.get("/match/{resume_id}/{job_id}", response_class=HTMLResponse)
async def match_detail(
    request: Request,
    resume_id: int,
    job_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Show detailed match information for a specific resume-job pair"""
    # Get resume
    result = await db.execute(
        select(Resume).where(Resume.id == resume_id)
    )
    resume = result.scalar_one_or_none()
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    # Get job
    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Get or calculate match
    result = await db.execute(
        select(Match).where(
            Match.resume_id == resume_id,
            Match.job_id == job_id
        )
    )
    match = result.scalar_one_or_none()
    
    if not match:
        # Calculate new match
        try:
            match_result = await matching_engine.calculate_job_match(
                resume.analysis_json or {},
                job,
                resume.parsed_text or "",
                job.description
            )
            
            # Save match to database
            match = Match(
                resume_id=resume_id,
                job_id=job_id,
                overall_score=match_result["overall_score"],
                skill_score=match_result["skill_score"],
                experience_score=match_result["experience_score"],
                education_score=match_result["education_score"],
                semantic_score=match_result["semantic_score"],
                matched_skills=match_result["matched_skills"],
                missing_skills=match_result["missing_skills"],
                analysis_text=match_result["analysis_text"]
            )
            db.add(match)
            await db.commit()
            await db.refresh(match)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error calculating match: {str(e)}")
    
    return templates.TemplateResponse("match_detail.html", {
        "request": request,
        "session_id": resume.session_id,
        "resume": resume,
        "job": job,
        "match": match
    })


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    ollama_available = ollama_service.check_availability()
    
    return {
        "status": "ok",
        "ollama": "available" if ollama_available else "unavailable",
        "model": settings.ollama_model
    }
