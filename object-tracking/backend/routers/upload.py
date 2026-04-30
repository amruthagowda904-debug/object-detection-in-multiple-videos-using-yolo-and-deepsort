"""
Upload Router
=============
POST /upload/image  — process a single image
POST /upload/video  — process a video file
"""

import os
import uuid
import cv2
import numpy as np
import asyncio
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

router = APIRouter()

ALLOWED_IMAGE = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
ALLOWED_VIDEO = {".mp4", ".avi", ".mov", ".mkv", ".wmv"}
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500 MB


def get_extension(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


@router.post("/image")
async def upload_image(
    file: UploadFile = File(...),
    camera_id: str = Form(default="image_upload"),
    owner_email: str = Form(default=""),
    police_email: str = Form(default=""),
):
    """Upload and process a single image."""
    ext = get_extension(file.filename)
    if ext not in ALLOWED_IMAGE:
        raise HTTPException(status_code=415, detail=f"Unsupported image type: {ext}")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")

    # Save file
    uid      = uuid.uuid4().hex[:8]
    save_path = f"uploads/{uid}_{file.filename}"
    with open(save_path, "wb") as f:
        f.write(content)

    # Run detection
    try:
        from utils.detector import get_tracker
        from utils.alerts import get_alert_manager

        tracker = get_tracker()
        result  = tracker.process_image(save_path, camera_id)

        # Alert check
        emails = [e for e in [owner_email, police_email] if e]
        mgr    = get_alert_manager()
        fired  = mgr.handle(camera_id, result["counts"], emails, camera_id, result["frame"])

        # Encode annotated frame to base64
        _, buf = cv2.imencode(".jpg", result["frame"], [cv2.IMWRITE_JPEG_QUALITY, 85])
        import base64
        img_b64 = base64.b64encode(buf).decode()

        return {
            "status":    "ok",
            "camera_id": camera_id,
            "filename":  file.filename,
            "counts":    result["counts"],
            "tracked":   result["tracked"],
            "alerts":    fired,
            "image_b64": img_b64,
            "history":   tracker.get_history(camera_id),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/video")
async def upload_video(
    file: UploadFile = File(...),
    camera_id: str = Form(default="video_upload"),
    owner_email: str = Form(default=""),
    police_email: str = Form(default=""),
):
    """Upload and process a video file. Returns per-frame summary."""
    ext = get_extension(file.filename)
    if ext not in ALLOWED_VIDEO:
        raise HTTPException(status_code=415, detail=f"Unsupported video type: {ext}")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")

    uid       = uuid.uuid4().hex[:8]
    save_path = f"uploads/{uid}_{file.filename}"
    with open(save_path, "wb") as f:
        f.write(content)

    try:
        from utils.detector import get_tracker
        from utils.alerts import get_alert_manager

        tracker  = get_tracker()
        mgr      = get_alert_manager()
        emails   = [e for e in [owner_email, police_email] if e]

        summary_counts: dict = {}
        all_alerts:     list = []
        frame_results:  list = []

        for result in tracker.process_video(save_path, camera_id):
            for cls, cnt in result["counts"].items():
                summary_counts[cls] = max(summary_counts.get(cls, 0), cnt)

            fired = mgr.handle(camera_id, result["counts"], emails, camera_id, result["frame"])
            all_alerts.extend(fired)

            frame_results.append({
                "frame":   result.get("frame_number", 0),
                "counts":  result["counts"],
                "tracked": [
                    {"id": t["id"], "class": t["class"]} for t in result["tracked"]
                ],
            })

        return {
            "status":        "ok",
            "camera_id":     camera_id,
            "filename":      file.filename,
            "total_frames":  len(frame_results),
            "peak_counts":   summary_counts,
            "alerts_fired":  len(all_alerts),
            "alerts":        all_alerts[:20],
            "history":       tracker.get_history(camera_id),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{camera_id}")
def get_upload_history(camera_id: str):
    """Get object tracking history for a camera."""
    from utils.detector import get_tracker
    tracker = get_tracker()
    return {"camera_id": camera_id, "history": tracker.get_history(camera_id)}
