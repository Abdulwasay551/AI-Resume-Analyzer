import pdfplumber
from docx import Document
import os
from typing import Optional


class ResumeParserError(Exception):
    """Custom exception for resume parsing errors"""
    pass


class ResumeParser:
    """Service to parse resumes from PDF and DOCX files"""
    
    @staticmethod
    async def parse_resume(file_path: str) -> str:
        """
        Parse resume from file and extract text content
        
        Args:
            file_path: Absolute path to the resume file
            
        Returns:
            Extracted text content
            
        Raises:
            ResumeParserError: If parsing fails
        """
        if not os.path.exists(file_path):
            raise ResumeParserError(f"File not found: {file_path}")
        
        file_extension = os.path.splitext(file_path)[1].lower()
        
        try:
            if file_extension == '.pdf':
                return await ResumeParser._extract_from_pdf(file_path)
            elif file_extension in ['.docx', '.doc']:
                return await ResumeParser._extract_from_docx(file_path)
            else:
                raise ResumeParserError(f"Unsupported file format: {file_extension}")
        except ResumeParserError:
            raise
        except Exception as e:
            raise ResumeParserError(f"Failed to parse resume: {str(e)}")
    
    @staticmethod
    async def _extract_from_pdf(file_path: str) -> str:
        """Extract text from PDF file"""
        text_content = []
        
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_content.append(text)
        except Exception as e:
            raise ResumeParserError(f"Failed to extract from PDF: {str(e)}")
        
        if not text_content:
            raise ResumeParserError("No text content found in PDF")
        
        return "\n\n".join(text_content)
    
    @staticmethod
    async def _extract_from_docx(file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = Document(file_path)
            text_content = []
            
            # Extract text from paragraphs
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text)
                    if row_text:
                        text_content.append(" | ".join(row_text))
        
        except Exception as e:
            raise ResumeParserError(f"Failed to extract from DOCX: {str(e)}")
        
        if not text_content:
            raise ResumeParserError("No text content found in DOCX")
        
        return "\n".join(text_content)


# Create singleton instance
resume_parser = ResumeParser()
