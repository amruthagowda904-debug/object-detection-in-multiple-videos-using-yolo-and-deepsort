"""
Stream Router
=============
GET  /stream/live/{camera_id}      — MJPEG stream from webcam / IP camera
GET  /stream/status                — current detection status for all cameras
POST /stream/start                 — start tracking a camera source
POST /stream/stop/{camera_id}      — stop a camera
"""

import cv2
import time
import threading
import numpy as np
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Dict, Optional

router = APIRouter()


class CameraStartRequest(BaseModel):
    camera_id:     str
    source:        str        # "0" for webcam, or RTSP/HTTP URL
    owner_email:   str = ""
    police_email:  str = ""
    camera_name:   str = "Camera"


# Active camera workers
_camera_workers: Dict[str, "CameraWorker"] = {}
_lock = threading.Lock()


class CameraWorker:
    """Background thread that reads frames, runs detection, and serves MJPEG."""

    def __init__(self, camera_id: str, source, owner_email: str, police_email: str, name: str):
        self.camera_id    = camera_id
        self.source       = source
        self.owner_email  = owner_email
        self.police_email = police_email
        self.name         = name
        self.running      = False
        self.latest_frame = None
        self.latest_result = {
            "counts": {}, "tracked": [], "alerts": [], "camera_id": camera_id
        }
        self._thread      = None

    def start(self):
        self.running  = True
        self._thread  = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False

    def _run(self):
        from utils.detector import get_tracker
        from utils.alerts import get_alert_manager

        tracker = get_tracker()
        mgr     = get_alert_manager()
        emails  = [e for e in [self.owner_email, self.police_email] if e]

        # Try to open video source
        src = int(self.source) if self.source.isdigit() else self.source
        cap = cv2.VideoCapture(src)

        if not cap.isOpened():
            print(f"[CameraWorker] Cannot open source: {self.source}")
            self.running = False
            return

        print(f"[CameraWorker] Started camera {self.camera_id}")

        while self.running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.1)
                continue

            result = tracker.process_frame(frame, self.camera_id)
            fired  = mgr.handle(
                self.camera_id, result["counts"], emails, self.name, result["frame"]
            )

            self.latest_result = {
                "counts":    result["counts"],
                "tracked":   result["tracked"],
                "alerts":    fired,
                "camera_id": self.camera_id,
            }

            # Encode and store latest frame
            _, buf = cv2.imencode(".jpg", result["frame"], [cv2.IMWRITE_JPEG_QUALITY, 80])
            self.latest_frame = buf.tobytes()

            time.sleep(0.03)  # ~30 FPS cap

        cap.release()
        print(f"[CameraWorker] Stopped camera {self.camera_id}")

    def frame_generator(self):
        """Yields MJPEG boundary chunks."""
        while self.running:
            frame = self.latest_frame
            if frame is None:
                time.sleep(0.05)
                continue
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n"
                + frame +
                b"\r\n"
            )
            time.sleep(0.03)


@router.post("/start")
def start_camera(req: CameraStartRequest):
    """Start tracking a live camera source."""
    with _lock:
        if req.camera_id in _camera_workers:
            worker = _camera_workers[req.camera_id]
            if worker.running:
                return {"status": "already_running", "camera_id": req.camera_id}
            worker.stop()

        worker = CameraWorker(
            camera_id    = req.camera_id,
            source       = req.source,
            owner_email  = req.owner_email,
            police_email = req.police_email,
            name         = req.camera_name,
        )
        worker.start()
        _camera_workers[req.camera_id] = worker

    return {"status": "started", "camera_id": req.camera_id}


@router.post("/stop/{camera_id}")
def stop_camera(camera_id: str):
    """Stop a camera worker."""
    with _lock:
        worker = _camera_workers.get(camera_id)
    if not worker:
        raise HTTPException(status_code=404, detail="Camera not found")
    worker.stop()
    return {"status": "stopped", "camera_id": camera_id}


@router.get("/live/{camera_id}")
def live_stream(camera_id: str):
    """MJPEG stream for a running camera."""
    worker = _camera_workers.get(camera_id)
    if not worker or not worker.running:
        raise HTTPException(status_code=404, detail="Camera not running")

    return StreamingResponse(
        worker.frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@router.get("/status")
def stream_status():
    """Return detection status for all active cameras."""
    result = {}
    for cam_id, worker in _camera_workers.items():
        result[cam_id] = {
            "running": worker.running,
            "name":    worker.name,
            "counts":  worker.latest_result.get("counts", {}),
            "tracked": len(worker.latest_result.get("tracked", [])),
        }
    return result


@router.get("/status/{camera_id}")
def camera_status(camera_id: str):
    """Return detection status for a specific camera."""
    worker = _camera_workers.get(camera_id)
    if not worker:
        raise HTTPException(status_code=404, detail="Camera not found")
    return {
        "camera_id": camera_id,
        "running":   worker.running,
        "name":      worker.name,
        **worker.latest_result,
    }
