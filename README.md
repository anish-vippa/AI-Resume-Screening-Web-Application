# TalentMatch - AI Resume Screening Web Application

TalentMatch is an explainable AI resume-screening web application built for recruiters and hiring teams. Upload a job description and several resumes, then review a ranked shortlist with skills, missing skills, strengths, experience signals, and CSV export.

> A score is a relevance signal to guide human review. It must not be used as an automated hiring decision.

## Features

- Upload up to 10 text-based PDF or DOCX resumes.
- Paste a job description or upload it as a TXT file.
- Extract resume text and rank candidates with TF-IDF and cosine similarity.
- ATS-style relevance scores with transparent skill and experience signals.
- Search candidates, filter by minimum score, inspect candidate details, and export a CSV report.
- Responsive, accessible HTML/CSS/JavaScript user interface.
- Uploads are temporary: source resume files are deleted immediately after extraction.

## Architecture

```mermaid
flowchart LR
    A[Recruiter browser] --> B[HTML, CSS, JavaScript]
    B --> C[Flask API]
    C --> D[PDF and DOCX parser]
    D --> E[Text cleaning]
    E --> F[TF-IDF and cosine similarity]
    F --> G[(SQLite results store)]
    F --> B
```

## Technologies used

- Frontend: HTML5, CSS3, vanilla JavaScript
- Backend: Python, Flask
- ML: scikit-learn TF-IDF vectorization and cosine similarity
- Parsing: pypdf and python-docx
- Storage: SQLite
- Production server: Gunicorn
- Deployment: Render 

## Folder structure

```text
AI Resume Screening Web Application/
├── Backend/
│   └── app.py
├── Frontend/
│   ├── index.html
│   ├── about.html
│   ├── app.js
│   ├── styles.css
│   └── favicon.svg
├── sample job description/
├── sample resumes/
├── .env.example
├── .gitignore
├── Procfile
├── requirements.txt
├── runtime.txt
└── start.bat
```

## Installation

### Windows quick start

Double-click `start.bat`. It creates a virtual environment when needed, installs dependencies, and starts the app. Keep the terminal window open, then visit `http://127.0.0.1:5000`.

### Manual setup

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python Backend/app.py
```

Open `http://127.0.0.1:5000` in a browser.

## Usage

1. Paste a job description or choose a TXT file.
2. Upload one or more PDF/DOCX resumes. The included DOCX files are ready for a demo.
3. Select **Screen candidates**.
4. Review the ranked ATS relevance scores, search/filter results, open details, or export CSV.


## Deployment on Render

Acess it here : 'https://ai-resume-screening-web-application-evzy.onrender.com/'

## Future improvements

- Semantic embeddings using Sentence Transformers.
- OCR for scanned/image-only resumes.
- PostgreSQL, authentication, role-based recruiter dashboards, and audit logs.
- Configurable skill taxonomy and job-specific weighting.
- Automated test suite and CI/CD pipeline.
- Bias testing, consent flows, retention controls, and human-review safeguards.


