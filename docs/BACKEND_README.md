# ExamAI Backend (FastAPI + Uvicorn)

FastAPI REST API for **ExamAI – Intelligent Examination and Assessment Platform** (`AI-Based Online Examination and Assessment Management System`).

## Setup & Execution (Windows PowerShell)

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Initialize MongoDB indexes & demo data (with MongoDB running):
```powershell
python -m scripts.create_indexes
python -m scripts.seed_admin
python -m scripts.seed_demo_data
```

Run the FastAPI server with Uvicorn:
```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## API Documentation
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Automated Tests
```powershell
.\venv\Scripts\python.exe -m pytest -v
```
