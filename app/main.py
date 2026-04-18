from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
from app.database.db import init_db
from app.config import get_settings
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for the application"""
    # Startup
    settings = get_settings()
    
    # Create upload directory if it doesn't exist
    os.makedirs(settings.upload_dir, exist_ok=True)
    
    # Initialize database
    await init_db()
    print("✓ Database initialized")
    
    yield
    
    # Shutdown
    print("Shutting down...")


# Initialize FastAPI app
app = FastAPI(
    title="AI Resume Analyzer",
    description="AI-powered resume analysis and job matching tool for recruiters",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Configure Jinja2 templates
templates = Jinja2Templates(directory="templates")

# Add custom template filters
from app.utils.helpers import format_date, truncate_text

templates.env.filters['format_date'] = format_date
templates.env.filters['truncate'] = truncate_text


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Temporary root endpoint"""
    return templates.TemplateResponse("index.html", {
        "request": request,
        "title": "AI Resume Analyzer"
    })


# Import and include routers
from app.routes import web

app.include_router(web.router)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "message": "AI Resume Analyzer is running"}
