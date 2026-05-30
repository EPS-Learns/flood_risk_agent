# Flood Risk Agent — Frontend (v1)

Active UI for the flood risk agent: side-by-side **map** and **chat**, wired to the FastAPI backend.

The older prototype lives in [`../frontend/`](../frontend/) and is not maintained.

## Setup

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL` in `.env.local` (default `http://localhost:8000`).

Start the backend from `backend/` before using chat:

```bash
uvicorn app.main:app --reload
```

Open [http://localhost:3000](http://localhost:3000). If the legacy `frontend/` app is also running, use `npm run dev -- -p 3001` for this app.

## Features

- **Map:** pan/zoom, click to pin, paste coordinates, copy, fly-to on selection
- **Chat:** LangGraph agent via `POST /api/v1/chat`, thread per session
- **Reports:** download PDF when the API returns `pdf_url`
- **Sync:** resolved `lat`/`lon` from chat responses move the map pin

## Project structure

```
src/
  app/           layout, page shell, globals
  components/    MapPanel, ChatPanel, CoordinateInput
  lib/           api client, coordinate parsing, Leaflet icons
```
