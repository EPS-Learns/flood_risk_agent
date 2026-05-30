# Flood Risk Agent

Flood Risk Agent is a full-stack flood-risk assessment application. It combines
a Next.js map/chat interface with a FastAPI backend, LangGraph orchestration,
Google Earth Engine feature extraction, CMIP6 climate data, a trained XGBoost
model, Gemini-powered chat responses, and PDF report generation.

## Features

- Interactive Leaflet map for selecting coordinates.
- Chat-based flood-risk assessment for a location and date.
- Automatic scenario selection:
  - `historical` for dates up to 2014.
  - `ssp245` and `ssp585` for dates after 2014.
- Google Earth Engine extraction for static geographic features.
- CMIP6 climate feature extraction for temperature, humidity, and precipitation.
- XGBoost flood-risk prediction with probability and top drivers.
- Gemini-based request orchestration and conversational explanations.
- PDF report generation with scenario results, key drivers, caveats, and workflow timeline.
- Session report dropdown and download support in the frontend.

## Project Structure

```text
flood_risk_agent/
  backend/
    app/
      api/                 FastAPI schemas and route handlers
      core/                Settings, GEE auth, run tracing
      graph/               LangGraph parent, flood-risk, and response graphs
      services/
        gee/               Google Earth Engine feature extraction
        ml/                Model loading, feature sanitation, prediction pipeline
        pdf/               ReportLab PDF generation
        rag/               Placeholder RAG modules
    models/
      flood_risk_xgb.joblib
    reports/              Generated PDF reports
    .env.example
  frontend/
    src/
      app/                 Next.js app shell and global styles
      components/          Map, chat, reports, composer, message components
      hooks/               Chat autoscroll hook
      lib/                 API client, coordinate parsing, theme/message helpers
    .env.example
  requirements.txt
  README.md
```

## Backend

The backend is a FastAPI application located in `backend/app`.

Main entry point:

```text
backend/app/main.py
```

Primary routes:

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/chat` | Main chat and flood-risk workflow |
| `POST` | `/api/v1/predict` | Programmatic point prediction |
| `GET` | `/api/v1/report/{report_id}` | Download generated PDF report |
| `GET` | `/api/v1/trace/{run_id}` | Read workflow trace events |
| `DELETE` | `/api/v1/trace/{run_id}` | Clear workflow trace events |

### Backend Workflow

```text
POST /api/v1/chat
  -> orchestrator_node
  -> flood_risk_node, when a complete new prediction is requested
  -> response_node
  -> optional PDF report
```

Key backend files:

- `backend/app/graph/parent_graph.py` - top-level LangGraph workflow.
- `backend/app/graph/flood_risk/subgraph.py` - flood-risk prediction subgraph.
- `backend/app/graph/flood_risk/nodes/ml_model.py` - scenario selection and model execution.
- `backend/app/services/ml/pipeline.py` - feature extraction plus prediction pipeline.
- `backend/app/services/gee/static.py` - static raster feature extraction.
- `backend/app/services/gee/cmip6.py` - CMIP6 climate feature extraction.
- `backend/app/graph/response/subgraph.py` - response and PDF workflow.
- `backend/app/services/pdf/pdf_generator.py` - ReportLab PDF generation.

## Frontend

The frontend is a Next.js application located in `frontend`.

Main entry point:

```text
frontend/src/app/page.tsx
```

Key frontend files:

- `frontend/src/components/MapPanel.tsx` - interactive map, date picker, coordinate selection.
- `frontend/src/components/ChatPanel.tsx` - chat UI and report controls.
- `frontend/src/components/ChatComposer.tsx` - message input and latest report download.
- `frontend/src/components/ReportsDropdown.tsx` - session report selector.
- `frontend/src/lib/api.ts` - backend API client.
- `frontend/src/lib/coordinates.ts` - coordinate parsing and validation.

## Prerequisites

- Python 3.10 or newer.
- Node.js and npm.
- Google Earth Engine account and credentials.
- Gemini API key.
- The trained model file at `backend/models/flood_risk_xgb.joblib`.

## Backend Setup

From the repository root:

```powershell
cd backend
copy .env.example .env
```

Edit `backend/.env`:

```env
GEMINI_API_KEY=your_gemini_api_key
EE_PROJECT=your_earth_engine_project
MODEL_PATH=./models/flood_risk_xgb.joblib
REPORTS_DIR=./reports
CHROMA_DIR=./chroma_data
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001
```

Install dependencies:

```powershell
cd E:\crq_aai\flood_risk_agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Start the backend from the `backend` directory:

```powershell
cd E:\crq_aai\flood_risk_agent\backend
uvicorn app.main:app --reload
```

The API should be available at:

```text
http://localhost:8000
```

Check health:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

## Frontend Setup

In a separate terminal:

```powershell
cd E:\crq_aai\flood_risk_agent\frontend
copy .env.example .env.local
npm install
npm run dev
```

The frontend should be available at:

```text
http://localhost:3000
```

If port `3000` is already in use:

```powershell
npm run dev -- --port 3001
```

## Environment Variables

### Backend

| Variable | Description |
| --- | --- |
| `GEMINI_API_KEY` | API key used by LangChain Gemini chat models |
| `EE_PROJECT` | Google Earth Engine project ID |
| `MODEL_PATH` | Path to the trained XGBoost model |
| `REPORTS_DIR` | Directory where generated PDFs and metadata are saved |
| `CHROMA_DIR` | Reserved for future Chroma/RAG storage |
| `CORS_ORIGINS` | Comma-separated frontend origins allowed by FastAPI CORS |

### Frontend

| Variable | Description |
| --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | Backend base URL, usually `http://localhost:8000` |

## API Examples

### Chat

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:8000/api/v1/chat `
  -ContentType "application/json" `
  -Body '{"message":"Assess flood risk at 25.612290, 85.124170 for 2049-07-24.","thread_id":"demo-thread"}'
```

### Prediction

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://localhost:8000/api/v1/predict `
  -ContentType "application/json" `
  -Body '{"lat":25.61229,"lon":85.12417,"date":"2049-07-24"}'
```

### Trace

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/trace/demo-thread
```

## Model Inputs

The model currently expects these sanitized feature names:

```text
elev_merit_m
rel_elev_500m_m
FloodZone_GFPLAIN
soil_texture_usda_0_10cm
lc_worldcover_2021
dist_water_m
t2m_daily_mean_K
d2m_daily_K
ppt_mean_1_7d
ppt_mean_8_30d
ppt_mean_31_60d
ppt_mean_61_120d
```

Static features are extracted from Google Earth Engine rasters. Climate features
are extracted from `NASA/GDDP-CMIP6` using the `ACCESS-CM2` model.

## Reports

When the response workflow creates a PDF, files are written to `REPORTS_DIR`.
By default this is:

```text
backend/reports
```

Each generated report can include:

- Location and assessment date.
- Scenario probabilities and labels.
- Plain-English summary.
- Key model drivers.
- Interpretation and caveats.
- Agent workflow timeline.

The frontend stores report links for the current browser session and exposes them
through the reports dropdown and latest-report download button.

## Development Notes

- Run backend commands from `backend` so relative paths resolve correctly.
- Google Earth Engine initialization happens on FastAPI startup and again inside the prediction pipeline.
- If Earth Engine credentials are missing, `ee.Authenticate()` may trigger an interactive authentication flow.
- `backend/app/services/rag` is currently placeholder code.
- `backend/app/api/routes/chat_old_may16.py` is legacy code and is not mounted by `backend/app/main.py`.
- There is no test suite currently checked into the project.

## Common Issues

### Frontend cannot reach backend

Check:

- Backend is running on `http://localhost:8000`.
- `frontend/.env.local` contains `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`.
- Backend `CORS_ORIGINS` includes the frontend origin.

### Model file not found

Check that this file exists:

```text
backend/models/flood_risk_xgb.joblib
```

Also check `MODEL_PATH` in `backend/.env`.

### Earth Engine authentication fails

Check:

- `EE_PROJECT` is set.
- The local environment has valid Earth Engine credentials.
- The Google account has access to the requested datasets and project.

### Chat fails before prediction

Check:

- `GEMINI_API_KEY` is set.
- The configured Gemini models are available for the key.

## Useful Commands

Backend:

```powershell
cd E:\crq_aai\flood_risk_agent\backend
uvicorn app.main:app --reload
```

Frontend:

```powershell
cd E:\crq_aai\flood_risk_agent\frontend
npm run dev
```

Frontend lint:

```powershell
cd E:\crq_aai\flood_risk_agent\frontend
npm run lint
```
