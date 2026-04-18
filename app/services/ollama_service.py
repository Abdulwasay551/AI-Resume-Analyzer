import ollama
import json
import re
from typing import Dict, Any, Optional
from datetime import datetime
from app.config import get_settings


class OllamaServiceError(Exception):
    """Custom exception for Ollama service errors"""
    pass


class OllamaService:
    """Service for interacting with Ollama LLM"""
    
    def __init__(self):
        self.settings = get_settings()
        self.model = self.settings.ollama_model
        self.base_url = self.settings.ollama_base_url
    
    def check_availability(self) -> bool:
        """Check if Ollama service is available"""
        try:
            ollama.list()
            return True
        except Exception:
            return False
    
    async def analyze_resume(self, resume_text: str) -> Dict[str, Any]:
        """
        Analyze resume text using Ollama
        
        Args:
            resume_text: The extracted text from resume
            
        Returns:
            Dictionary containing analysis results
        """
        prompt = f"""Analyze this resume and extract ALL information in JSON format. Be thorough and extract everything available.

Resume:
{resume_text[:4000]}

Extract ALL available information and respond with valid JSON:
{{
  "skills": ["list ALL technical and soft skills mentioned"],
  "experience_years": <total years of WORK experience as a number, or null if not clear>,
  "job_titles": ["list ALL job titles/positions mentioned"],
  "education": {{
    "level": "highest degree (e.g., Bachelor's, Master's, PhD, High School, Certificate)",
    "field": "major/field of study",
    "institution": "university/school name"
  }},
  "contact": {{
    "email": "email address if present",
    "phone": "phone number if present",
    "linkedin": "LinkedIn URL if present"
  }},
  "key_achievements": ["list notable achievements, awards, or accomplishments"],
  "career_summary": "brief 1-2 sentence summary of career"
}}

IMPORTANT RULES:
- Extract ALL skills mentioned (programming languages, frameworks, tools, soft skills)
- For experience_years: Count only WORK experience, not education years
  * If resume says "Recent Graduate", "Fresh Graduate", or only has internships: use 0
  * If resume says "Entry Level" or similar: use 0 or 1
  * Calculate from work history start dates, not graduation dates
  * If unclear or no work experience mentioned: use null
- If education section exists, extract degree, field, and institution
- Look for contact information anywhere in the resume  
- If something is not present, use null for that field (not empty string)
- Be comprehensive - extract everything you find"""

        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {
                        'role': 'system',
                        'content': 'You are an expert resume analyzer. Extract ALL information thoroughly. Always respond with valid JSON only, no additional text.'
                    },
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                options={
                    'temperature': 0.1,
                    'num_predict': 1000,
                }
            )
            
            content = response['message']['content']
            
            # Try to parse JSON from response
            try:
                # Remove markdown code blocks if present
                if '```json' in content:
                    content = content.split('```json')[1].split('```')[0]
                elif '```' in content:
                    content = content.split('```')[1].split('```')[0]
                
                analysis = json.loads(content.strip())
                
                # Post-process to ensure correct format
                if not analysis.get('skills'):
                    analysis['skills'] = []
                if not analysis.get('job_titles'):
                    analysis['job_titles'] = []
                
                # Validate and sanitize experience_years
                exp_years = analysis.get('experience_years')
                if exp_years is not None:
                    try:
                        exp_years = int(exp_years)
                        # Sanity check: reasonable range is 0-40 years
                        if exp_years < 0 or exp_years > 40:
                            print(f"Warning: Unreasonable experience_years ({exp_years}), attempting fallback extraction")
                            analysis['experience_years'] = self._estimate_experience(resume_text)
                        elif exp_years > 0 and ('recent graduate' in resume_text.lower() or 
                                               'fresh graduate' in resume_text.lower()):
                            # Override if text clearly indicates recent graduate
                            analysis['experience_years'] = 0
                    except (ValueError, TypeError):
                        analysis['experience_years'] = self._estimate_experience(resume_text)
                    
                # If Ollama missed basic info, try regex extraction
                if not analysis.get('contact') or not analysis['contact']:
                    analysis['contact'] = self._extract_contact_info(resume_text)
                elif isinstance(analysis['contact'], dict):
                    # Merge with regex extraction
                    regex_contact = self._extract_contact_info(resume_text)
                    for key in ['email', 'phone', 'linkedin']:
                        if not analysis['contact'].get(key) and regex_contact.get(key):
                            analysis['contact'][key] = regex_contact[key]
                
                print(f"Ollama analysis extracted: {len(analysis.get('skills', []))} skills, experience: {analysis.get('experience_years')} years, education: {bool(analysis.get('education'))}, contact: {bool(analysis.get('contact'))}")
                return analysis
                
            except json.JSONDecodeError as e:
                print(f"JSON parse error: {e}. Content: {content[:200]}")
                # Return enhanced fallback
                return self._get_fallback_analysis(resume_text)
                
        except Exception as e:
            print(f"Ollama error: {str(e)}")
            return self._get_fallback_analysis(resume_text)
    
    async def score_ats_compatibility(self, resume_text: str) -> Dict[str, Any]:
        """
        Score resume for ATS compatibility
        
        Returns:
            Dictionary with score and issues
        """
        prompt = f"""Analyze this resume for ATS (Applicant Tracking System) compatibility.

Resume:
{resume_text[:2000]}

Respond with JSON:
{{
  "score": <0-100>,
  "issues": ["issue1", "issue2", ...],
  "strengths": ["strength1", "strength2", ...]
}}

Consider:
- Standard section headings (Experience, Education, Skills)
- Simple formatting (no tables, columns)
- Keyword usage
- Contact information presence
- Clear structure"""

        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': 'You are an ATS compatibility expert. Respond with valid JSON.'},
                    {'role': 'user', 'content': prompt}
                ],
                options={'temperature': 0.2}
            )
            
            content = response['message']['content']
            
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                content = content.split('```')[1].split('```')[0]
            
            result = json.loads(content.strip())
            return result
            
        except Exception as e:
            print(f"ATS scoring error: {str(e)}")
            return {"score": 70, "issues": [], "strengths": []}
    
    async def get_improvement_suggestions(self, resume_text: str, analysis: Dict) -> list:
        """
        Get suggestions for improving the resume
        
        Returns:
            List of suggestion dictionaries
        """
        prompt = f"""Based on this resume analysis, provide 5 actionable improvement suggestions.

Resume excerpt:
{resume_text[:1500]}

Current analysis:
- Skills found: {len(analysis.get('skills', []))}
- Experience: {analysis.get('experience_years', 'unknown')} years
- Education: {analysis.get('education', {}).get('level', 'unknown')}

Respond with JSON:
{{
  "suggestions": [
    {{"priority": "high/medium/low", "issue": "what's wrong", "recommendation": "how to fix"}},
    ...
  ]
}}"""

        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': 'You are a resume improvement expert. Provide actionable advice in JSON format.'},
                    {'role': 'user', 'content': prompt}
                ],
                options={'temperature': 0.4}
            )
            
            content = response['message']['content']
            
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                content = content.split('```')[1].split('```')[0]
            
            result = json.loads(content.strip())
            return result.get('suggestions', [])
            
        except Exception:
            return self._get_default_suggestions()
    
    async def calculate_semantic_similarity(self, resume_text: str, job_description: str) -> float:
        """
        Calculate semantic similarity between resume and job description
        
        Returns:
            Similarity score (0-100)
        """
        prompt = f"""Compare this resume to the job description and rate how well they match.

Resume summary:
{resume_text[:1000]}

Job description:
{job_description[:1000]}

On a scale of 0-100, how well does this candidate's background match the job requirements?
Consider skills, experience level, domain knowledge, and role fit.

Respond with just a number between 0 and 100."""

        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {'role': 'system', 'content': 'You are a job matching expert. Respond with only a number.'},
                    {'role': 'user', 'content': prompt}
                ],
                options={'temperature': 0.2}
            )
            
            content = response['message']['content'].strip()
            # Extract number from response
            import re
            numbers = re.findall(r'\d+', content)
            if numbers:
                score = int(numbers[0])
                return min(100, max(0, score))
            
            return 50.0
            
        except Exception:
            return 50.0
    
    def _get_fallback_analysis(self, resume_text: str) -> Dict[str, Any]:
        """Provide enhanced analysis when Ollama is unavailable or fails"""
        text_lower = resume_text.lower()
        
        # Extract skills - expanded list
        common_skills = [
            # Programming languages
            'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 'go',
            'rust', 'swift', 'kotlin', 'scala', 'r', 'matlab', 'sql',
            # Web technologies
            'react', 'angular', 'vue', 'node.js', 'express', 'django', 'flask', 'fastapi',
            'spring', 'asp.net', 'html', 'css', 'bootstrap', 'tailwind',
            # Databases
            'mysql', 'postgresql', 'mongodb', 'redis', 'cassandra', 'oracle', 'sqlite',
            # Cloud & DevOps
            'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'jenkins', 'git', 'gitlab',
            'terraform', 'ansible', 'ci/cd',
            # ML/AI
            'machine learning', 'deep learning', 'tensorflow', 'pytorch', 'scikit-learn',
            'nlp', 'computer vision', 'neural networks', 'ai',
            # Data
            'pandas', 'numpy', 'data analysis', 'data science', 'big data', 'spark',
            'tableau', 'power bi', 'excel',
            # Other
            'agile', 'scrum', 'jira', 'rest api', 'graphql', 'microservices', 'testing',
            'leadership', 'project management', 'communication'
        ]
        found_skills = []
        for skill in common_skills:
            if skill in text_lower:
                found_skills.append(skill.title())
        
        # Extract contact information
        contact = self._extract_contact_info(resume_text)
        
        # Extract education
        education = self._extract_education_info(resume_text)
        
        # Extract job titles 
        job_titles = self._extract_job_titles(resume_text)
        
        # Estimate years of experience
        experience_years = self._estimate_experience(resume_text)
        
        return {
            "skills": found_skills,
            "experience_years": experience_years,
            "job_titles": job_titles,
            "education": education,
            "contact": contact,
            "key_achievements": [],
            "career_summary": "Resume analysis completed with basic extraction"
        }
    
    def _extract_contact_info(self, text: str) -> Dict[str, Any]:
        """Extract contact information using regex"""
        contact = {}
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            contact['email'] = emails[0]
        
        # Extract phone (various formats)
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        phones = re.findall(phone_pattern, text)
        if phones:
            contact['phone'] = ''.join(phones[0]) if isinstance(phones[0], tuple) else phones[0]
        
        # Extract LinkedIn
        linkedin_pattern = r'(?:linkedin\.com/in/|linkedin\.com/profile/)([a-zA-Z0-9-]+)'
        linkedin = re.search(linkedin_pattern, text.lower())
        if linkedin:
            contact['linkedin'] = f"linkedin.com/in/{linkedin.group(1)}"
        elif 'linkedin.com' in text.lower():
            contact['linkedin'] = 'See resume for LinkedIn profile'
        
        return contact if contact else None
    
    def _extract_education_info(self, text: str) -> Dict[str, Any]:
        """Extract education information"""
        text_lower = text.lower()
        education = {}
        
        # Look for degree keywords
        degrees = {
            'phd': 'PhD', 'ph.d': 'PhD', 'doctorate': 'PhD',
            'master': "Master's", 'msc': "Master's", 'm.sc': "Master's",
            'mba': 'MBA', 'm.b.a': 'MBA',
            'bachelor': "Bachelor's", 'bsc': "Bachelor's", 'b.sc': "Bachelor's",
            'ba': "Bachelor's", 'b.a': "Bachelor's", 'bs': "Bachelor's", 'b.s': "Bachelor's",
            'associate': "Associate's", 'diploma': 'Diploma',
            'high school': 'High School'
        }
        
        for key, value in degrees.items():
            if key in text_lower:
                education['level'] = value
                break
        
        # Look for common fields of study
        fields = [
            'computer science', 'information technology', 'software engineering',
            'electrical engineering', 'mechanical engineering', 'civil engineering',
            'business administration', 'management', 'finance', 'accounting',
            'mathematics', 'statistics', 'data science', 'artificial intelligence',
            'physics', 'chemistry', 'biology', 'psychology', 'economics'
        ]
        
        for field in fields:
            if field in text_lower:
                education['field'] = field.title()
                break
        
        # Look for university/college
        uni_pattern = r'(university|college|institute|school)\s+of\s+([A-Z][a-zA-Z\s]+)'
        uni_match = re.search(uni_pattern, text, re.IGNORECASE)
        if uni_match:
            education['institution'] = uni_match.group(0)
        elif 'university' in text_lower or 'college' in text_lower:
            # Look for capitalized words near "university" or "college"
            words = text.split()
            for i, word in enumerate(words):
                if word.lower() in ['university', 'college']:
                    # Get surrounding words that are capitalized
                    institution_parts = []
                    for j in range(max(0, i-3), min(len(words), i+4)):
                        if words[j] and words[j][0].isupper() and len(words[j]) > 2:
                            institution_parts.append(words[j])
                    if institution_parts:
                        education['institution'] = ' '.join(institution_parts[:4])
                        break
        
        return education if education else None
    
    def _extract_job_titles(self, text: str) -> list:
        """Extract potential job titles"""
        # Common job titles
        common_titles = [
            'software engineer', 'senior software engineer', 'junior software engineer',
            'full stack developer', 'frontend developer', 'backend developer',
            'devops engineer', 'data scientist', 'data analyst', 'data engineer',
            'machine learning engineer', 'ai engineer', 'research scientist',
            'product manager', 'project manager', 'program manager',
            'qa engineer', 'test engineer', 'quality assurance',
            'system administrator', 'network engineer', 'security engineer',
            'technical lead', 'team lead', 'engineering manager', 'cto', 'ceo',
            'intern', 'graduate', 'consultant', 'analyst'
        ]
        
        text_lower = text.lower()
        found_titles = []
        
        for title in common_titles:
            if title in text_lower:
                found_titles.append(title.title())
        
        # Remove duplicates while preserving order
        seen = set()
        unique_titles = []
        for title in found_titles:
            if title.lower() not in seen:
                seen.add(title.lower())
                unique_titles.append(title)
        
        return unique_titles[:5]  # Return top 5
    
    def _estimate_experience(self, text: str) -> Optional[int]:
        """Estimate years of experience from resume"""
        text_lower = text.lower()
        
        # First, check for entry-level indicators
        entry_indicators = [
            'recent graduate', 'fresh graduate', 'new graduate',
            'entry level', 'entry-level', 'no experience',
            'seeking first position', 'career starter'
        ]
        
        for indicator in entry_indicators:
            if indicator in text_lower:
                return 0
        
        # Check for "graduate" without much else (probably recent grad)
        if 'graduate' in text_lower and 'years' not in text_lower[:500]:
            # Check if it's within first 500 chars (likely summary/title)
            return 0
        
        # Look for explicit mentions like "5 years of experience"
        exp_patterns = [
            r'(\d+)\+?\s*years?\s+(?:of\s+)?experience',
            r'experience[:\s]+(\d+)\+?\s*years?',
            r'(\d+)\+?\s*years?\s+in\s+',
        ]
        
        for pattern in exp_patterns:
            exp_match = re.search(pattern, text_lower)
            if exp_match:
                years = int(exp_match.group(1))
                # Sanity check: 0-40 years is reasonable
                if 0 <= years <= 40:
                    return years
        
        # Try to find work experience section and extract years from there
        work_section_patterns = [
            r'(?:work\s+)?experience[:\s]+(.*?)(?:education|skills|projects|$)',
            r'employment\s+history[:\s]+(.*?)(?:education|skills|projects|$)',
            r'professional\s+experience[:\s]+(.*?)(?:education|skills|projects|$)',
        ]
        
        work_text = None
        for pattern in work_section_patterns:
            match = re.search(pattern, text_lower, re.DOTALL | re.IGNORECASE)
            if match:
                work_text = match.group(1)
                break
        
        # If we found work section, look for year ranges there
        if work_text:
            # Look for year ranges like "2020-2023" or "2020-Present"
            range_pattern = r'(20\d{2})\s*[-–—]\s*(?:(20\d{2})|present|current)'
            ranges = re.findall(range_pattern, work_text, re.IGNORECASE)
            
            if ranges:
                current_year = datetime.now().year
                total_months = 0
                
                for start_year, end_year in ranges:
                    start = int(start_year)
                    if start > current_year:  # Future date, skip
                        continue
                    
                    if end_year:
                        end = int(end_year)
                        if end > current_year:
                            end = current_year
                    else:  # "Present" or "Current"
                        end = current_year
                    
                    # Calculate months for this position
                    duration = end - start
                    total_months += duration * 12
                
                # Convert to years and cap
                if total_months > 0:
                    years = total_months // 12
                    if years <= 40:  # Reasonable cap
                        return int(years)
        
        # Fallback: look at all years in document, but be conservative
        year_pattern = r'\b(20\d{2})\b'  # Only 2000s to avoid birth years
        years = re.findall(year_pattern, text)
        
        if len(years) >= 2:
            years = [int(y) for y in years]
            current_year = datetime.now().year
            years = [y for y in years if y <= current_year]  # Filter future years
            
            if years:
                years.sort()
                # Use most recent span (likely work experience, not education)
                if len(years) >= 2:
                    # Estimate based on earliest to current, but be conservative
                    oldest_relevant = years[0]
                    
                    # If oldest year is very recent (within 2 years), probably entry level
                    if current_year - oldest_relevant <= 2:
                        return 1
                    
                    # If span is reasonable (under 15 years), use it
                    experience = current_year - oldest_relevant
                    if experience <= 15:
                        return min(experience, 12)  # Cap conservatively
        
        # If we have "intern" or "internship" but no other experience, return 0
        if 'intern' in text_lower and 'years' not in text_lower[:1000]:
            return 0
        
        return None
    
    def _get_default_suggestions(self) -> list:
        """Default improvement suggestions"""
        return [
            {
                "priority": "high",
                "issue": "Generic suggestions available",
                "recommendation": "Use action verbs to start bullet points (e.g., 'Led', 'Developed', 'Managed')"
            },
            {
                "priority": "medium",
                "issue": "Quantify achievements",
                "recommendation": "Add numbers and metrics to demonstrate impact (e.g., '25% increase in efficiency')"
            },
            {
                "priority": "medium",
                "issue": "Tailor to job description",
                "recommendation": "Include keywords from the target job description"
            }
        ]


# Create singleton instance
ollama_service = OllamaService()
