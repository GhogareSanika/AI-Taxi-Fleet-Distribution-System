# AI Taxi Fleet Management and Demand Prediction System

Complete end-to-end final-year engineering project integrating a Scikit-learn Random Forest demand prediction model (trained on 160,609 historical NCR 2024 ride records), a FastAPI + SQLite/SQLAlchemy backend, a decoupled Driver Allocation Engine, and a React + Vite + Tailwind CSS + Recharts + Leaflet frontend for a Pune, Maharashtra pilot demonstration.

## Project Architecture
- `ml/`: Data preprocessing (`preprocessing.py`), Random Forest Regressor training & evaluation (`train_model.py`), inference (`predict_demand.py`), hotspot classification (`hotspot_detection.py`), and driver allocation engine (`allocation_engine.py`).
- `backend/app/`: FastAPI REST API (`main.py`), SQLAlchemy ORM (`models/entities.py`), role-based JWT auth (`services/auth_service.py`), idempotent seed script (`seed.py`), and modular route handlers (`routes/`).
- `frontend/src/`: React 18 + Vite + Tailwind CSS SaaS interface with Admin and Driver role-based dashboards, Recharts analytics, and Leaflet OpenStreetMap hotspot maps.
- `docs/ML_THRESHOLDS.md`: Documentation of distribution-derived demand thresholds and NCR vs. Pune data separation.

## Running Locally on Windows

### 1. Train ML Model & Seed Database (First-Time Setup)
```powershell
python -m ml.train_model
python -m backend.app.seed
```

### 2. Start Backend (FastAPI)
```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Start Frontend (Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

## Demo Login Credentials (Development Only)
- **Admin:** `admin@taxifleet.com` / `admin123`
- **Driver:** `driver@taxifleet.com` / `driver123`

## Running Automated Tests
```powershell
python -m pytest backend/tests -v
```
