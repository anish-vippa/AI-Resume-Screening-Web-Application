"""Flask application for the AI Resume Screening project."""
import os
import re
import sqlite3
import uuid
from pathlib import Path

from docx import Document
from flask import Flask, jsonify, request, send_from_directory
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "Frontend"
UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
DATABASE = Path(__file__).resolve().parent / "screening.db"
ALLOWED_EXTENSIONS = {"pdf", "docx"}

UPLOAD_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB total request limit
app.config["JSON_SORT_KEYS"] = False

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was", "were",
    "will", "with", "you", "your", "this", "these", "those", "their", "our", "we",
}
SKILLS = [
    "python", "java", "javascript", "typescript", "html", "css", "react", "flask", "fastapi",
    "django", "sql", "sqlite", "postgresql", "mysql", "mongodb", "aws", "azure", "docker",
    "git", "github", "machine learning", "deep learning", "data analysis", "pandas", "numpy",
    "scikit-learn", "tensorflow", "pytorch", "nlp", "llm", "rest api", "api", "linux",
    "power bi", "tableau", "excel", "figma", "node.js", "nodejs",
]
EDUCATION = ["b.tech", "bachelor", "b.e.", "master", "m.tech", "b.sc", "m.sc", "mba", "phd"]


def db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialise_database():
    with db_connection() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS screening_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_description TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                filename TEXT NOT NULL,
                score REAL NOT NULL,
                skills TEXT NOT NULL,
                missing_skills TEXT NOT NULL,
                strengths TEXT NOT NULL,
                weaknesses TEXT NOT NULL,
                education TEXT NOT NULL,
                experience_years INTEGER NOT NULL,
                resume_text TEXT NOT NULL,
                FOREIGN KEY(session_id) REFERENCES screening_sessions(id)
            )"""
        )


def clean_text(text):
    """Lowercase, clean, tokenise, remove stop words and lightly lemmatise words."""
    tokens = re.findall(r"[a-zA-Z+#.]+", text.lower())
    cleaned = []
    for token in tokens:
        if token in STOP_WORDS or len(token) < 2:
            continue
        # Small dependency-free lemmatisation suitable for this take-home project.
        if token.endswith("ies") and len(token) > 4:
            token = token[:-3] + "y"
        elif token.endswith("ing") and len(token) > 5:
            token = token[:-3]
        elif token.endswith("ed") and len(token) > 4:
            token = token[:-2]
        elif token.endswith("s") and len(token) > 4:
            token = token[:-1]
        cleaned.append(token)
    return " ".join(cleaned)


def extract_text(file_path):
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(str(file_path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if suffix == ".docx":
        document = Document(str(file_path))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)
    raise ValueError("Only PDF and DOCX files are supported.")


def find_items(text, options):
    text = text.lower()
    return [item for item in options if re.search(r"(?<!\w)" + re.escape(item) + r"(?!\w)", text)]


def find_experience_years(text):
    matches = re.findall(r"(\d+)\+?\s*(?:years?|yrs?)", text.lower())
    return max((int(value) for value in matches), default=0)


def build_candidate(name, filename, resume_text, job_skills, job_education, score):
    candidate_skills = find_items(resume_text, SKILLS)
    education = find_items(resume_text, EDUCATION)
    missing = [skill for skill in job_skills if skill not in candidate_skills]
    matching = [skill for skill in candidate_skills if skill in job_skills]
    experience = find_experience_years(resume_text)
    strengths = []
    if matching:
        strengths.append(f"Matches {len(matching)} requested skill(s): {', '.join(matching[:5])}")
    if experience:
        strengths.append(f"Mentions {experience}+ year(s) of experience")
    if education and (not job_education or any(item in job_education for item in education)):
        strengths.append(f"Relevant education found: {', '.join(education[:2])}")
    weaknesses = []
    if missing:
        weaknesses.append(f"Missing requested skills: {', '.join(missing[:5])}")
    if not experience:
        weaknesses.append("No clear years-of-experience figure found")
    if not strengths:
        strengths.append("Resume text was successfully extracted for comparison")
    return {
        "name": name, "filename": filename, "score": round(float(score) * 100, 1),
        "skills": candidate_skills, "missing_skills": missing, "strengths": strengths,
        "weaknesses": weaknesses, "education": education, "experience_years": experience,
        "resume_text": resume_text,
    }


@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/about")
def about():
    return send_from_directory(FRONTEND_DIR, "about.html")


@app.route("/api/health")
def health_check():
    return jsonify({"status": "healthy", "service": "TalentMatch AI Resume Screening"})


@app.route("/api/screen", methods=["POST"])
def screen_resumes():
    job_description = request.form.get("job_description", "").strip()
    job_file = request.files.get("job_file")
    if job_file and job_file.filename:
        if not job_file.filename.lower().endswith(".txt"):
            return jsonify({"error": "Job description file must be a .txt file."}), 400
        job_description = job_file.read().decode("utf-8", errors="ignore").strip()
    files = request.files.getlist("resumes")
    valid_files = [file for file in files if file and file.filename]
    if len(job_description) < 30:
        return jsonify({"error": "Please provide a job description with at least 30 characters."}), 400
    if not valid_files:
        return jsonify({"error": "Please upload at least one PDF or DOCX resume."}), 400
    if len(valid_files) > 10:
        return jsonify({"error": "Please upload a maximum of 10 resumes at once."}), 400

    resumes = []
    errors = []
    for file in valid_files:
        filename = secure_filename(file.filename)
        extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if extension not in ALLOWED_EXTENSIONS:
            errors.append(f"{filename}: unsupported format")
            continue
        # A unique temporary filename prevents collisions between simultaneous uploads.
        path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{filename}"
        file.save(path)
        try:
            text = extract_text(path).strip()
            if len(text) < 30:
                raise ValueError("could not extract enough readable text")
            resumes.append((Path(filename).stem.replace("_", " ").title(), filename, text))
        except Exception as error:
            errors.append(f"{filename}: {error}")
        finally:
            path.unlink(missing_ok=True)
    if not resumes:
        return jsonify({"error": "No readable resumes were found.", "details": errors}), 400

    processed = [clean_text(job_description)] + [clean_text(item[2]) for item in resumes]
    matrix = TfidfVectorizer(ngram_range=(1, 2), max_features=3000).fit_transform(processed)
    scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    job_skills = find_items(job_description, SKILLS)
    job_education = find_items(job_description, EDUCATION)
    candidates = [
        build_candidate(name, filename, text, job_skills, job_education, score)
        for (name, filename, text), score in zip(resumes, scores)
    ]
    candidates.sort(key=lambda item: item["score"], reverse=True)

    with db_connection() as connection:
        cursor = connection.execute("INSERT INTO screening_sessions (job_description) VALUES (?)", (job_description,))
        session_id = cursor.lastrowid
        for candidate in candidates:
            cursor = connection.execute(
                """INSERT INTO candidates (session_id, name, filename, score, skills, missing_skills,
                strengths, weaknesses, education, experience_years, resume_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (session_id, candidate["name"], candidate["filename"], candidate["score"],
                 ", ".join(candidate["skills"]), ", ".join(candidate["missing_skills"]),
                 " | ".join(candidate["strengths"]), " | ".join(candidate["weaknesses"]),
                 ", ".join(candidate["education"]), candidate["experience_years"], candidate["resume_text"]),
            )
            candidate["id"] = cursor.lastrowid
    return jsonify({"session_id": session_id, "job_skills": job_skills, "candidates": candidates, "warnings": errors})


@app.route("/api/candidates/<int:candidate_id>")
def candidate_details(candidate_id):
    with db_connection() as connection:
        candidate = connection.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
    if not candidate:
        return jsonify({"error": "Candidate not found."}), 404
    result = dict(candidate)
    for field in ["skills", "missing_skills", "education"]:
        result[field] = [item for item in result[field].split(", ") if item]
    for field in ["strengths", "weaknesses"]:
        result[field] = [item for item in result[field].split(" | ") if item]
    return jsonify(result)


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"error": "Files are too large. Keep the total upload below 16 MB."}), 413


if __name__ == "__main__":
    initialise_database()
    app.run(
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
    )
else:
    initialise_database()
