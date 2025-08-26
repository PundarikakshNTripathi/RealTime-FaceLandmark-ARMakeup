# Virtual Makeup — Full Project (Local + Web)

Author: Pundarikaksh Narayan Tripathi  
Date: 2025-08-26

## Overview

This repo contains:
- `local_version/virtual_makeup.py` — original OpenCV + MediaPipe webcam demo (standalone)
- `web_version/` — fullstack web application:
  - `backend/` — FastAPI server with:
    - WebSocket `/ws` (realtime frame processing)
    - REST `/snapshot` (upload image -> get processed)
    - Auth endpoints `/auth/register` & `/auth/login` (optional)
  - `frontend/` — Next.js + TypeScript + Tailwind UI with live webcam, controls, and snapshot

The frontend sends compressed JPEG frames via WebSocket to the backend; backend runs MediaPipe + OpenCV overlays and returns processed frames.

---

## Quick local run (no Docker) — step-by-step

> Use Python 3.10–3.11 and Node 18+.

### 1) Backend (FastAPI)
1. Open a terminal.
2. `cd Major_Project_Sem_1/web_version/backend`
3. Create virtual environment (Linux/macOS):
   ```bash
   python -m venv .venv
   source .venv/bin/activate