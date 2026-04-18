"""
Seed database with sample job postings
"""
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.db import async_session_maker, init_db
from app.models.models import Job


SAMPLE_JOBS = [
    {
        "title": "Junior Software Engineer",
        "company": "Tech Innovations Inc.",
        "seniority": "Entry",
        "description": """We are seeking a motivated Junior Software Engineer to join our development team. 
        You will work on building web applications using modern technologies and collaborate with senior engineers 
        to deliver high-quality software solutions. This is a great opportunity for recent graduates or developers 
        with 1-2 years of experience to grow their skills in a supportive environment.""",
        "requirements_json": {
            "required_skills": ["Python", "JavaScript", "HTML", "CSS", "Git", "SQL"],
            "preferred_skills": ["React", "FastAPI", "Django", "PostgreSQL"],
            "min_experience_years": 0,
            "max_experience_years": 2,
            "education_level": "Bachelor's",
            "education_field": "Computer Science"
        }
    },
    {
        "title": "Senior Full Stack Developer",
        "company": "Digital Solutions Ltd.",
        "seniority": "Senior",
        "description": """Join our team as a Senior Full Stack Developer and lead the development of scalable 
        web applications. You will architect solutions, mentor junior developers, and work directly with product 
        managers to deliver features. We're looking for someone with 5+ years of experience who can handle both 
        frontend and backend development with expertise in modern frameworks.""",
        "requirements_json": {
            "required_skills": ["Python", "JavaScript", "React", "Node.js", "PostgreSQL", "Docker", "AWS"],
            "preferred_skills": ["TypeScript", "Kubernetes", "Redis", "GraphQL", "CI/CD"],
            "min_experience_years": 5,
            "max_experience_years": 10,
            "education_level": "Bachelor's",
            "education_field": "Computer Science"
        }
    },
    {
        "title": "Data Scientist",
        "company": "Analytics Pro",
        "seniority": "Mid",
        "description": """We're looking for a Data Scientist to analyze complex datasets and build machine learning 
        models that drive business decisions. You'll work with large-scale data, develop predictive models, and 
        communicate insights to stakeholders. The ideal candidate has 3-5 years of experience and strong statistical 
        and programming skills.""",
        "requirements_json": {
            "required_skills": ["Python", "Machine Learning", "Statistics", "SQL", "Pandas", "NumPy"],
            "preferred_skills": ["TensorFlow", "PyTorch", "Scikit-learn", "R", "Tableau", "Big Data"],
            "min_experience_years": 3,
            "max_experience_years": 5,
            "education_level": "Master's",
            "education_field": "Data Science"
        }
    },
    {
        "title": "Frontend Developer (React)",
        "company": "WebApps Co.",
        "seniority": "Mid",
        "description": """Join our frontend team to build beautiful, responsive user interfaces using React. 
        You'll collaborate with designers and backend developers to create seamless user experiences. We need 
        someone with 2-4 years of experience who is passionate about clean code and modern web technologies.""",
        "requirements_json": {
            "required_skills": ["JavaScript", "React", "HTML", "CSS", "Git", "RESTful APIs"],
            "preferred_skills": ["TypeScript", "Redux", "Next.js", "Tailwind CSS", "Jest"],
            "min_experience_years": 2,
            "max_experience_years": 4,
            "education_level": "Bachelor's",
            "education_field": None
        }
    },
    {
        "title": "DevOps Engineer",
        "company": "Cloud Systems Inc.",
        "seniority": "Senior",
        "description": """We're seeking an experienced DevOps Engineer to manage our cloud infrastructure and 
        CI/CD pipelines. You'll work on automating deployments, monitoring systems, and ensuring high availability. 
        The ideal candidate has 5+ years of experience with cloud platforms and infrastructure as code.""",
        "requirements_json": {
            "required_skills": ["AWS", "Docker", "Kubernetes", "Linux", "Python", "Terraform", "CI/CD"],
            "preferred_skills": ["Ansible", "Jenkins", "Prometheus", "Grafana", "ELK Stack"],
            "min_experience_years": 5,
            "max_experience_years": None,
            "education_level": "Bachelor's",
            "education_field": "Computer Science"
        }
    },
    {
        "title": "Backend Engineer (Python)",
        "company": "API Masters",
        "seniority": "Mid",
        "description": """We need a Backend Engineer to design and build robust APIs and microservices. 
        You'll work with Python frameworks like Django or FastAPI, manage databases, and ensure system scalability. 
        This role requires 3-5 years of backend development experience.""",
        "requirements_json": {
            "required_skills": ["Python", "Django", "FastAPI", "PostgreSQL", "RESTful APIs", "Git"],
            "preferred_skills": ["Redis", "RabbitMQ", "Docker", "AWS", "Microservices"],
            "min_experience_years": 3,
            "max_experience_years": 5,
            "education_level": "Bachelor's",
            "education_field": "Computer Science"
        }
    },
    {
        "title": "Mobile App Developer (React Native)",
        "company": "Mobile First Co.",
        "seniority": "Mid",
        "description": """Join our mobile team to develop cross-platform applications using React Native. 
        You'll build features for both iOS and Android, integrate with backend APIs, and ensure smooth 
        performance. We're looking for 2-4 years of mobile development experience.""",
        "requirements_json": {
            "required_skills": ["JavaScript", "React Native", "Mobile Development", "Git", "RESTful APIs"],
            "preferred_skills": ["TypeScript", "Redux", "Firebase", "iOS", "Android"],
            "min_experience_years": 2,
            "max_experience_years": 4,
            "education_level": "Bachelor's",
            "education_field": None
        }
    },
    {
        "title": "Machine Learning Engineer",
        "company": "AI Innovations",
        "seniority": "Senior",
        "description": """We're hiring a Machine Learning Engineer to design and deploy ML models at scale. 
        You'll work on NLP, computer vision, or recommendation systems, and collaborate with data scientists 
        and engineers. This role requires 4+ years of ML experience and strong software engineering skills.""",
        "requirements_json": {
            "required_skills": ["Python", "Machine Learning", "TensorFlow", "PyTorch", "Deep Learning", "Docker"],
            "preferred_skills": ["Kubernetes", "MLOps", "NLP", "Computer Vision", "Spark"],
            "min_experience_years": 4,
            "max_experience_years": None,
            "education_level": "Master's",
            "education_field": "Machine Learning"
        }
    },
    {
        "title": "QA Automation Engineer",
        "company": "Quality First Software",
        "seniority": "Mid",
        "description": """Join our QA team to build and maintain automated testing frameworks. You'll write 
        test scripts, integrate tests into CI/CD pipelines, and ensure product quality. We need someone with 
        3-5 years of QA automation experience.""",
        "requirements_json": {
            "required_skills": ["Python", "Selenium", "Test Automation", "Git", "CI/CD"],
            "preferred_skills": ["Pytest", "Jest", "Cypress", "JMeter", "API Testing"],
            "min_experience_years": 3,
            "max_experience_years": 5,
            "education_level": "Bachelor's",
            "education_field": None
        }
    },
    {
        "title": "Product Manager (Technical)",
        "company": "Product Leaders Inc.",
        "seniority": "Senior",
        "description": """We're seeking a Technical Product Manager to define product strategy and roadmap. 
        You'll work closely with engineering, design, and business teams to deliver innovative products. 
        The ideal candidate has 5+ years of PM experience and a technical background.""",
        "requirements_json": {
            "required_skills": ["Product Management", "Agile", "User Stories", "Roadmapping", "Analytics"],
            "preferred_skills": ["SQL", "Python", "JIRA", "Figma", "A/B Testing"],
            "min_experience_years": 5,
            "max_experience_years": None,
            "education_level": "Bachelor's",
            "education_field": None
        }
    },
    {
        "title": "UI/UX Designer",
        "company": "Design Studios",
        "seniority": "Mid",
        "description": """Join our design team to create intuitive and beautiful user interfaces. You'll 
        conduct user research, create wireframes and prototypes, and work with developers to implement designs. 
        We need 2-4 years of UI/UX experience.""",
        "requirements_json": {
            "required_skills": ["UI Design", "UX Design", "Figma", "Wireframing", "Prototyping"],
            "preferred_skills": ["Sketch", "Adobe XD", "User Research", "HTML", "CSS"],
            "min_experience_years": 2,
            "max_experience_years": 4,
            "education_level": "Bachelor's",
            "education_field": "Design"
        }
    },
    {
        "title": "Database Administrator",
        "company": "DataOps Solutions",
        "seniority": "Senior",
        "description": """We're looking for a Database Administrator to manage and optimize our database 
        systems. You'll handle performance tuning, backup and recovery, and ensure data security. This role 
        requires 5+ years of DBA experience with PostgreSQL or MySQL.""",
        "requirements_json": {
            "required_skills": ["PostgreSQL", "MySQL", "SQL", "Database Administration", "Performance Tuning"],
            "preferred_skills": ["MongoDB", "Redis", "Backup & Recovery", "Replication", "Security"],
            "min_experience_years": 5,
            "max_experience_years": None,
            "education_level": "Bachelor's",
            "education_field": "Computer Science"
        }
    },
]


async def seed_jobs():
    """Seed the database with sample jobs"""
    print("Initializing database...")
    await init_db()
    
    print("Adding sample jobs...")
    async with async_session_maker() as session:
        try:
            for job_data in SAMPLE_JOBS:
                job = Job(**job_data, is_active=True, is_custom=False)
                session.add(job)
            
            await session.commit()
            print(f"✓ Successfully added {len(SAMPLE_JOBS)} sample jobs to the database!")
            
        except Exception as e:
            print(f"Error seeding database: {e}")
            await session.rollback()


if __name__ == "__main__":
    asyncio.run(seed_jobs())
