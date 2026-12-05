<div align="center">

# 🩺 DoctorOS

### AI-Powered Clinical Management System with Document OCR and RAG-Based Patient History Assistant

*Doctors don't lack patient data. They lack time to find it.*

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20+%20pgvector-336791?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-4%20-8E75B2?logo=googlegemini&logoColor=white)

</div>

---

## 💡 The Problem

In a study of ~155,000 US physicians across ~100 million patient encounters, doctors spent an average of **16 min 14 sec per encounter inside the EHR** (*Annals of Internal Medicine, 2020*).

The history is rarely *missing*. It is **buried** in scanned prescriptions, lab PDFs and handwritten notes.

**DoctorOS doesn't just store records. It reads them, structures them, and answers questions about them, with a source for every claim.**

> ⚠️ DoctorOS is a **clinical decision-support tool**. It never diagnoses or prescribes, and every AI output carries a "requires clinical review" label.

---

## ✨ Features

| | Feature | What it does |
|---|---|---|
| 👤 | **Patient Management** | Registration with auto-generated unique ID (`DOS-YYYY-000001`), search and pagination |
| 📅 | **Appointments & Visits** | Overlap detection, status tracking, visits with prescriptions |
| 📄 | **Document OCR** | Upload PDF / PNG / JPG; PyMuPDF + OpenCV + Tesseract extract page-aware text |
| 🧾 | **AI Extraction** | Regex + Gemini pull out diagnoses, medicines, dates and lab values |
| ✅ | **Human-in-the-Loop Review** | Every AI-extracted item must be approved, corrected or rejected by a doctor |
| 🧠 | **Patient-Scoped RAG Assistant** | Ask in plain English; get answers with clickable `[S1]` citations (document + page + date) |
| 💬 | **Multi-turn Chat** | Persistent, per-doctor conversation threads |
| 📋 | **Clinical Summary** | AI summary built from the patient's timeline, with references |
| 🕒 | **Unified Timeline** | Visits, documents and lab results in one chronological view |
| 🛡️ | **Audit Logging** | Every sensitive read and write is recorded |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A[React + TypeScript<br/>Vite · Tailwind] -->|HTTPS · JWT| B[FastAPI Backend]
    B --> C[(PostgreSQL 16<br/>+ pgvector)]
    B --> D[Tesseract · PyMuPDF · OpenCV<br/>local OCR]
    B --> E[Google Gemini API<br/>LLM + Embeddings]
    B --> F[(uploads/<br/>UUID files)]
```

### 🔎 How the RAG pipeline works

```mermaid
flowchart TD
    Q["Doctor's question"] --> G{"Appointment-based<br/>authorization"}
    G -->|no appointment| X["403 Forbidden"]
    G -->|authorized| V["pgvector cosine search<br/>top 20"]
    G -->|authorized| K["PostgreSQL full-text search<br/>top 20"]
    V --> R["Reciprocal Rank Fusion<br/>k = 60"]
    K --> R
    R --> T["Top 5 chunks<br/>filtered by patient_id in SQL"]
    T --> L["Gemini 2.5 Flash<br/>temperature 0.2"]
    L --> C["Citation validator<br/>[S1] ... [S5]"]
    C --> Z["Cited answer + audit log"]
```

- **Patient isolation at the database level:** `WHERE patient_id = :id` runs *inside* the SQL query, with a second ownership check in code.
- **Why hybrid search?** Vector search catches meaning ("high sugar" ≈ "elevated glucose"). Keyword search catches exact terms ("HbA1c", "500mg").
- **Anti-hallucination:** the AI answers only from retrieved context, document text is treated as untrusted data (prompt-injection rule), and fake citations are rejected.

---

## 🧰 Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios, React Hook Form |
| **Backend** | Python, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, Uvicorn |
| **Database** | PostgreSQL 16, pgvector (HNSW cosine index), GIN full-text index |
| **AI** | Gemini 2.5 Flash, `gemini-embedding-001` (768-dim), tiktoken |
| **OCR** | Tesseract, PyMuPDF, OpenCV |
| **Security** | JWT (HS256, 30 min), bcrypt, role + appointment-based access |
| **Tooling** | Docker Compose, pytest, Git |

---

## 📁 Project Structure

```
DoctorOS/
├── DoctorOS-AI/              # FastAPI backend
│   ├── app/
│   │   ├── api/              # routers + auth dependencies
│   │   ├── core/             # config, security, audit
│   │   ├── models/           # 15 SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   └── services/         # OCR, chunking, extraction, RAG, review, summaries
│   ├── alembic/              # 11 database migrations
│   ├── tests/
│   ├── docker-compose.yml
│   └── create_doctor.py      # CLI to create doctor accounts
└── doctoros-frontend/        # React app
    └── src/                  # api · components · contexts · hooks · pages · types
```

---

## 🚀 Getting Started

### Prerequisites
Python 3.12+ · Node.js 18+ · Docker Desktop · [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) · a [Gemini API key](https://aistudio.google.com/)

### 1. Backend

```bash
cd DoctorOS-AI
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

docker-compose up -d            # PostgreSQL + pgvector
alembic upgrade head            # create tables
python create_doctor.py         # create your doctor login
uvicorn app.main:app --reload   # http://localhost:8000  (docs at /docs)
```

Create `DoctorOS-AI/.env`:

```env
DATABASE_URL=postgresql://<user>:<password>@localhost:5432/<db>
SECRET_KEY=<long-random-string>
GEMINI_API_KEY=<your-gemini-key>
# optional
GEMINI_MODEL=gemini-2.5-flash
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 2. Frontend

```bash
cd doctoros-frontend
npm install
cp .env.example .env            # set VITE_API_BASE_URL if needed
npm run dev                     # http://localhost:5173
```

### 3. Try it
1. Sign in → create a **synthetic** patient → book an appointment (this unlocks the AI features)
2. Upload a PDF in the **Documents** tab → watch OCR run
3. Open the **Review Dashboard** → approve extracted values
4. Open **AI Assistant** → ask *"What were the patient's last lab results?"* → click the `[S1]` citation

---

## 🔐 Security & Privacy

- bcrypt password hashing; JWT with 30-minute expiry; no public sign-up
- Two access layers: role check + **appointment-based patient authorization** (cancelled / no-show appointments grant no access)
- Immutable **audit log** of reads, creates, reviews, questions and summaries (IDs only, no raw clinical text)
- **Synthetic data only.** Designed with India's DPDP Act, 2023 in mind

---

## 🗺️ Roadmap & Known Limitations

- [ ] Auto-generate embeddings right after OCR (currently a separate service call)
- [ ] Lab trend charts and outlier flags (Z-score / IQR)
- [ ] Medical-history and allergy APIs (models exist, routes pending)
- [ ] Patient edit and list endpoints for appointments, visits and documents
- [ ] Pass chat history to the LLM for better follow-up questions
- [ ] Admin and Receptionist roles
- [ ] Celery + Redis workers and object storage for scale

---

## 📸 Screenshots

<!-- Add your screenshots here -->
| Login | Dashboard |
|---|---|
| ![Login](docs/login.png) | ![Dashboard](docs/dashboard.png) |

| AI Assistant with citations | Review Dashboard |
|---|---|
| ![AI](docs/ai-chat.png) | ![Review](docs/review.png) |

---

## 👨‍💻 Author

**Hrishit Nagar** · B.Tech CSE, Medicaps University, Indore
[LinkedIn](https://linkedin.com/in/hrishit-nagar) · [GitHub](https://github.com/hrishitnagar) · nagarhrishit21@gmail.com

---

<div align="center">

*AI that assists the doctor, never replaces them.* 🩺

</div>
