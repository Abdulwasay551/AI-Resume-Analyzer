import uuid
import os
from datetime import datetime, timedelta
from typing import Optional


def generate_session_id() -> str:
    """Generate a unique session ID"""
    return str(uuid.uuid4())


def generate_filename(original_filename: str, session_id: str) -> str:
    """Generate a unique filename for uploaded files"""
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    name, ext = os.path.splitext(original_filename)
    # Sanitize filename
    name = "".join(c for c in name if c.isalnum() or c in (' ', '-', '_')).strip()
    return f"{session_id}_{timestamp}_{name}{ext}"


def get_file_extension(filename: str) -> str:
    """Get file extension in lowercase"""
    return os.path.splitext(filename)[1].lower()


def is_allowed_file(filename: str) -> bool:
    """Check if file extension is allowed"""
    allowed_extensions = {'.pdf', '.docx', '.doc'}
    return get_file_extension(filename) in allowed_extensions


def format_date(date_obj: datetime) -> str:
    """Format datetime object for display"""
    return date_obj.strftime("%b %d, %Y at %I:%M %p")


def calculate_session_expiry() -> datetime:
    """Calculate session expiry datetime"""
    from app.config import get_settings
    settings = get_settings()
    return datetime.utcnow() + timedelta(days=settings.session_expiry_days)


def clean_text(text: str) -> str:
    """Clean and normalize extracted text"""
    if not text:
        return ""
    
    # Remove excessive whitespace
    lines = [line.strip() for line in text.split('\n')]
    lines = [line for line in lines if line]  # Remove empty lines
    
    # Join with single newlines
    cleaned = '\n'.join(lines)
    
    return cleaned


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to specified length"""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."
