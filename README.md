# AI Resume Analyzer + Job Matching

An intelligent resume analysis and job matching tool powered by AI, built for recruiters and HR professionals. Analyze candidate resumes, extract key information, and match candidates to job openings automatically using local AI processing with Ollama.

## ✨ Features

- **📄 Resume Analysis**: Upload and parse PDF/DOCX resumes automatically
- **🤖 AI-Powered Extraction**: Extract skills, experience, education, and contact information using Ollama llama3.2:1b
- **📊 Smart Scoring**: Multi-factor scoring system (skills, experience, education, ATS compatibility)
- **🎯 Job Matching**: Automatically match candidates to job openings with detailed breakdowns
- **🔒 Privacy-First**: All processing happens locally - no data sent to external APIs
- **⚡ Fast & Efficient**: Process multiple resumes in seconds
- **🎨 Beautiful UI**: Modern, responsive interface built with Tailwind CSS

## 🛠️ Tech Stack

- **Backend**: Python 3.9+, FastAPI
- **Frontend**: Jinja2 templates, Tailwind CSS
- **AI**: Ollama (llama3.2:1b model)
- **Database**: SQLite (development) / PostgreSQL (production-ready)
- **Resume Parsing**: pdfplumber, python-docx

## 📋 Prerequisites

1. **Python 3.9 or higher**
2. **Ollama installed and running**
   ```bash
   # Install Ollama (Linux/Mac)
   curl https://ollama.ai/install.sh | sh
   
   # Pull the llama3.2:1b model
   ollama pull llama3.2:1b
   
   # Verify Ollama is running
   ollama list
   ```

## 🚀 Installation

1. **Clone or navigate to the project directory**
   ```bash
   cd "AI Resume Analyzer"
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Seed the database with sample jobs**
   ```bash
   python seed_db.py
   ```

5. **Run the application**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Open your browser**
   ```
   http://localhost:8000
   ```

## 📖 Usage Guide

### For Recruiters

1. **Upload Resumes**
   - Go to the home page
   - Drag and drop or click to upload multiple resume files (PDF/DOCX)
   - Files are processed automatically

2. **View Dashboard**
   - See all uploaded resumes with scores
   - Click "View Analysis" for detailed breakdown
   - Access individual candidate profiles

3. **Analyze Resumes**
   - Review extracted skills, experience, and education
   - See ATS compatibility score
   - Get improvement suggestions

4. **Match to Jobs**
   - Click "Match to Jobs" on any resume
   - See ranked job matches with percentage scores
   - View detailed match breakdowns (skills, experience, education)
   - Identify matched vs. missing skills

5. **Compare Candidates**
   - Select multiple candidates
   - Compare side-by-side for specific positions
   - Make informed hiring decisions

### Working with Jobs

- Browse available jobs at `/jobs`
- Pre-seeded database includes 12 sample tech jobs
- Jobs span various seniorities: Entry, Mid, Senior
- Each job includes detailed requirements and skill lists

## 🏗️ Project Structure

```
AI Resume Analyzer/
├── app/
│   ├── config.py              # Configuration settings
│   ├── main.py                # FastAPI application
│   ├── database/
│   │   └── db.py             # Database connection
│   ├── models/
│   │   ├── models.py         # SQLAlchemy models
│   │   └── schemas.py        # Pydantic schemas
│   ├── routes/
│   │   └── web.py            # Web routes
│   ├── services/
│   │   ├── resume_parser.py  # Resume parsing logic
│   │   ├── ollama_service.py # Ollama AI integration
│   │   └── matching_engine.py # Job matching algorithms
│   └── utils/
│       └── helpers.py        # Utility functions
├── static/
│   ├── css/                  # Stylesheets
│   ├── js/                   # JavaScript files
│   └── uploads/              # Uploaded files storage
├── templates/
│   ├── base.html            # Base template
│   ├── index.html           # Home page
│   ├── dashboard.html       # Resume dashboard
│   ├── analysis.html        # Detailed analysis view
│   ├── matches.html         # Job matches view
│   └── jobs.html            # Jobs listing
├── tests/                   # Test files
├── seed_db.py              # Database seeding script
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## 🔧 Configuration

Edit `.env` file to customize settings:

```env
DATABASE_URL=sqlite+aiosqlite:///./resume_analyzer.db
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:1b
UPLOAD_DIR=static/uploads
MAX_UPLOAD_SIZE=10485760  # 10MB
SESSION_EXPIRY_DAYS=7
```

## 📊 Scoring System

### Resume Quality Score (0-100)
- **Completeness** (20%): All key sections present
- **Experience Quality** (25%): Years and relevance
- **Skills Breadth** (25%): Number and variety of skills
- **ATS Compatibility** (15%): Machine readability
- **Achievements** (15%): Quantified results

### Job Match Score (0-100)
- **Skills Match** (40%): Required skills present
- **Experience Match** (25%): Years of experience alignment
- **Education Match** (15%): Degree level and field
- **Semantic Similarity** (20%): Overall fit based on AI analysis

## 🧪 Testing

Run tests with pytest:
```bash
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=app --cov-report=html
```

## 🚀 Production Deployment

### Using Docker (Recommended)

1. **Build the image**
   ```bash
   docker build -t resume-analyzer .
   ```

2. **Run the container**
   ```bash
   docker run -d -p 8000:8000 -v $(pwd)/data:/app/data resume-analyzer
   ```

### Manual Deployment

1. **Use PostgreSQL** instead of SQLite
   - Update `DATABASE_URL` in `.env`
   - Install `psycopg2-binary`

2. **Set up reverse proxy** (Nginx/Apache)

3. **Use process manager** (systemd/supervisor)

4. **Configure HTTPS** with Let's Encrypt

## 🔒 Security Considerations

- All resume processing happens locally (privacy-first)
- Session-based authentication (no user accounts by default)
- File upload validation and sanitization
- Secure file storage with unique naming
- Session expiry after 7 days of inactivity

## 🐛 Troubleshooting

### Ollama not available
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama service
ollama serve
```

### Resume parsing errors
- Ensure PDF files are not password-protected
- Check file format (only PDF and DOCX supported)
- Verify file size is under 10MB

### Database errors
```bash
# Reset database
rm resume_analyzer.db
python seed_db.py
```

## 📚 API Endpoints

- `GET /` - Home page
- `POST /upload` - Upload resumes
- `GET /dashboard/{session_id}` - Resume dashboard
- `GET /analysis/{resume_id}` - Detailed analysis
- `GET /match/{resume_id}` - Job matches
- `GET /jobs` - List all jobs
- `GET /health` - Health check

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

This project is open-source and available under the MIT License.

## 🙏 Acknowledgments

- **Ollama** for providing local AI inference
- **FastAPI** for the excellent web framework
- **Tailwind CSS** for the beautiful UI components
- **pdfplumber** for PDF text extraction

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review troubleshooting section

---

**Built with ❤️ using Python, FastAPI, and Ollama**

*Last updated: March 2026*
