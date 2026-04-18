from typing import Dict, List, Any, Optional
from app.services.ollama_service import ollama_service


class MatchingEngine:
    """Service for matching resumes to jobs and calculating scores"""
    
    def __init__(self):
        self.ollama = ollama_service
    
    def calculate_resume_score(self, analysis: Dict[str, Any]) -> float:
        """
        Calculate overall resume quality score (0-100)
        
        Scoring breakdown:
        - Completeness (20 points): Has all key sections
        - Experience relevance (25 points): Quality of experience
        - Skills breadth (25 points): Number and relevance of skills
        - ATS compatibility (15 points): Machine readability
        - Quantified achievements (15 points): Use of metrics
        """
        score = 0.0
        
        # Completeness (20 points)
        completeness = 0
        if analysis.get('skills') and len(analysis['skills']) > 0:
            completeness += 5
        if analysis.get('experience_years') is not None:
            completeness += 5
        if analysis.get('education'):
            completeness += 5
        if analysis.get('contact'):
            completeness += 5
        score += completeness
        
        # Experience relevance (25 points)
        experience_years = analysis.get('experience_years', 0) or 0
        if experience_years > 0:
            # Scale: 0-2 years = 10pts, 3-5 years = 17pts, 6+ years = 25pts
            if experience_years <= 2:
                score += min(experience_years * 5, 10)
            elif experience_years <= 5:
                score += 10 + ((experience_years - 2) * 2.3)
            else:
                score += 25
        
        # Skills breadth (25 points)
        skills_count = len(analysis.get('skills', []))
        if skills_count > 0:
            # Scale: More skills = better, cap at 15 skills for max points
            score += min((skills_count / 15) * 25, 25)
        
        # ATS compatibility (15 points)
        ats_score = analysis.get('ats_score', 70)
        score += (ats_score / 100) * 15
        
        # Quantified achievements (15 points)
        achievements = analysis.get('key_achievements', [])
        if achievements:
            # Give points based on number of achievements
            score += min(len(achievements) * 3, 15)
        else:
            score += 5  # Base points
        
        return round(min(score, 100), 2)
    
    def skill_match(self, resume_skills: List[str], job_skills: List[str]) -> Dict[str, Any]:
        """
        Match resume skills against job requirements
        
        Returns:
            Dictionary with matched/missing skills and score
        """
        # Normalize skills for comparison
        resume_skills_lower = [s.lower().strip() for s in resume_skills]
        job_skills_lower = [s.lower().strip() for s in job_skills]
        
        # Find exact matches
        matched = []
        for job_skill in job_skills:
            for resume_skill in resume_skills:
                if self._skills_match(job_skill, resume_skill):
                    matched.append(job_skill)
                    break
        
        # Find missing skills
        missing = [skill for skill in job_skills if skill.lower() not in [m.lower() for m in matched]]
        
        # Calculate score
        if len(job_skills) == 0:
            score = 100.0
        else:
            score = (len(matched) / len(job_skills)) * 100
        
        return {
            "score": round(score, 2),
            "matched": matched,
            "missing": missing,
            "match_count": len(matched),
            "required_count": len(job_skills)
        }
    
    def _skills_match(self, skill1: str, skill2: str) -> bool:
        """Check if two skills match (fuzzy matching)"""
        s1 = skill1.lower().strip()
        s2 = skill2.lower().strip()
        
        # Exact match
        if s1 == s2:
            return True
        
        # Handle common variations
        synonyms = {
            'js': 'javascript',
            'ts': 'typescript',
            'py': 'python',
            'k8s': 'kubernetes',
            'react.js': 'react',
            'node.js': 'node',
            'vue.js': 'vue',
        }
        
        s1_normalized = synonyms.get(s1, s1)
        s2_normalized = synonyms.get(s2, s2)
        
        if s1_normalized == s2_normalized:
            return True
        
        # Check if one is substring of other (e.g., "Python" matches "Python 3")
        if s1 in s2 or s2 in s1:
            return True
        
        return False
    
    def experience_match(self, resume_years: Optional[int], 
                        job_min_years: Optional[int],
                        job_max_years: Optional[int] = None) -> float:
        """
        Calculate experience level match score
        
        Returns:
            Score (0-100)
        """
        if resume_years is None:
            return 50.0  # Neutral score when unknown
        
        if job_min_years is None:
            return 100.0  # No requirement specified
        
        if resume_years >= job_min_years:
            # Has minimum required experience
            if job_max_years and resume_years > job_max_years:
                # Overqualified - slight penalty
                excess = resume_years - job_max_years
                penalty = min(excess * 5, 20)  # Max 20 point penalty
                return 100.0 - penalty
            else:
                return 100.0
        else:
            # Under-qualified - larger penalty
            shortage = job_min_years - resume_years
            penalty = shortage * 15  # 15 points per missing year
            return max(0, 100 - penalty)
    
    def education_match(self, resume_education: Optional[Dict],
                       job_education_level: Optional[str],
                       job_education_field: Optional[str] = None) -> float:
        """
        Calculate education match score
        
        Returns:
            Score (0-100)
        """
        if not job_education_level:
            return 100.0  # No requirement
        
        if not resume_education:
            return 50.0  # Unknown education
        
        resume_level = (resume_education.get('level', '') or '').lower()
        job_level = job_education_level.lower()
        
        # Education level hierarchy
        levels = {
            'highschool': 1,
            'high school': 1,
            'associate': 2,
            'bachelor': 3,
            'bachelors': 3,
            'master': 4,
            'masters': 4,
            'mba': 4,
            'phd': 5,
            'doctorate': 5
        }
        
        resume_level_num = 0
        job_level_num = 0
        
        for key, value in levels.items():
            if key in resume_level:
                resume_level_num = value
                break
        
        for key, value in levels.items():
            if key in job_level:
                job_level_num = value
                break
        
        if resume_level_num == 0:
            score = 50.0  # Unknown level
        elif resume_level_num >= job_level_num:
            score = 100.0  # Meets or exceeds requirement
        else:
            # Lower education level
            gap = job_level_num - resume_level_num
            score = max(0, 100 - (gap * 25))
        
        # Field match bonus
        if job_education_field and resume_education.get('field'):
            resume_field = (resume_education.get('field', '') or '').lower()
            job_field = job_education_field.lower()
            if job_field in resume_field or resume_field in job_field:
                score = min(100, score + 10)  # 10 point bonus for field match
        
        return score
    
    async def calculate_job_match(self, 
                                  resume_analysis: Dict[str, Any],
                                  job: Any,
                                  resume_text: str,
                                  job_description: str) -> Dict[str, Any]:
        """
        Calculate comprehensive job match score
        
        Args:
            resume_analysis: Analysis results from Ollama
            job: Job model instance
            resume_text: Full resume text
            job_description: Full job description
            
        Returns:
            Dictionary with overall score and breakdown
        """
        requirements = job.requirements_json or {}
        
        # Calculate individual scores
        skill_result = self.skill_match(
            resume_analysis.get('skills', []),
            requirements.get('required_skills', [])
        )
        
        experience_score = self.experience_match(
            resume_analysis.get('experience_years'),
            requirements.get('min_experience_years'),
            requirements.get('max_experience_years')
        )
        
        education_score = self.education_match(
            resume_analysis.get('education'),
            requirements.get('education_level'),
            requirements.get('education_field')
        )
        
        # Semantic similarity (using Ollama)
        semantic_score = await self.ollama.calculate_semantic_similarity(
            resume_text, job_description
        )
        
        # Calculate weighted overall score
        overall_score = (
            skill_result['score'] * 0.40 +
            experience_score * 0.25 +
            education_score * 0.15 +
            semantic_score * 0.20
        )
        
        # Generate analysis text
        analysis_text = self._generate_match_analysis(
            overall_score, skill_result, experience_score, education_score
        )
        
        return {
            "overall_score": round(overall_score, 2),
            "skill_score": skill_result['score'],
            "experience_score": round(experience_score, 2),
            "education_score": round(education_score, 2),
            "semantic_score": round(semantic_score, 2),
            "matched_skills": skill_result['matched'],
            "missing_skills": skill_result['missing'],
            "analysis_text": analysis_text
        }
    
    def _generate_match_analysis(self, overall_score: float,
                                skill_result: Dict, experience_score: float,
                                education_score: float) -> str:
        """Generate human-readable match analysis"""
        if overall_score >= 85:
            fit = "excellent"
        elif overall_score >= 70:
            fit = "good"
        elif overall_score >= 60:
            fit = "fair"
        else:
            fit = "below average"
        
        analysis = f"This candidate is a {fit} match for this position (overall score: {overall_score:.0f}/100). "
        
        matched_count = len(skill_result['matched'])
        required_count = skill_result['required_count']
        
        if matched_count == required_count:
            analysis += f"The candidate has all {required_count} required skills. "
        elif matched_count > 0:
            analysis += f"The candidate has {matched_count} out of {required_count} required skills. "
        else:
            analysis += "The candidate is missing key required skills. "
        
        if experience_score >= 90:
            analysis += "Experience level is well-aligned with requirements. "
        elif experience_score >= 70:
            analysis += "Experience level is acceptable. "
        else:
            analysis += "Experience level may not fully meet requirements. "
        
        return analysis
    
    def rank_candidates(self, matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Rank candidates by match score
        
        Args:
            matches: List of match result dictionaries
            
        Returns:
            Sorted list of matches (highest score first)
        """
        return sorted(matches, key=lambda x: x['overall_score'], reverse=True)


# Create singleton instance
matching_engine = MatchingEngine()
