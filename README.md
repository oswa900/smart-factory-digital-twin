# Smart Factory Digital Twin — Full-Stack Platform

![CI Pipeline](https://github.com/oswa900/smart-factory-digital-twin/actions/workflows/ci.yml/badge.svg)

Decoupled **Full-Stack Digital Twin** for a 4-stage automotive assembly line (`Stamping -> CNC Machining -> Laser Welding -> EOL Vision QA`) with **FastAPI**, **React + Vite**, **SQLite / PostgreSQL**, and **Docker Compose**.

```mermaid
flowchart LR
    UI["React + Vite SCADA UI (:5173)"] -->|REST / JSON| API["FastAPI Backend (:8000)"]
    API --> TWIN["Digital Twin & What-If Engine"]
    API --> DB[("SQLite / PostgreSQL")]
```

## Architecture

- **Simulation & Alert Engine (`src/`):** Models hourly throughput, WIP queues, kWh energy consumption, What-If ROI, and automated work orders.
- **REST API (`backend/`):** FastAPI service exposing `/api/health`, `/api/simulate`, `/api/work-orders`, and `PATCH /api/work-orders/{id}`.
- **SCADA Web UI (`frontend/`):** React + Vite SPA with Dark/Light mode, interactive What-If parameters, station bottleneck bars, and work-order table.
- **Containerization (`docker-compose.yml`):** Single-command multi-container orchestration.

## How to Run

### Option A: Docker Compose (Recommended)

```bash
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API Docs (Swagger): `http://localhost:8000/docs`

### Option B: Local Dev

```bash
# Terminal 1 — Backend
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

## Testing

```bash
python -m unittest discover -s tests -v
```
