from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from app.core.config import settings

router = APIRouter()


@router.get("/report/{thread_id}")
def download_report(thread_id: str):
    reports_dir = Path(settings.REPORTS_DIR)
    path = reports_dir / f"{thread_id}.pdf"
    if not path.is_file():
        return JSONResponse({"error": "Report not found"}, status_code=404)

    display_name = f"flood-risk_{thread_id}.pdf"
    meta_path = reports_dir / f"{thread_id}.json"

    if meta_path.is_file():
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            display_name = meta.get("report_download_name", display_name)
        except Exception:
            pass

    return FileResponse(
        str(path),
        media_type="application/pdf",
        filename=display_name,
    )



# from fastapi import APIRouter
# from fastapi.responses import FileResponse
# import os

# router = APIRouter()

# @router.get("/report/{thread_id}")
# def download_report(thread_id: str):
#     path = f"./reports/{thread_id}.pdf"
#     if not os.path.exists(path):
#         return {"error": "Report not found"}
#     return FileResponse(path, media_type="application/pdf",
#                         filename=f"flood_risk_{thread_id}.pdf")