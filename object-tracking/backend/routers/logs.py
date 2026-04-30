"""logs.py — Object detection logs"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/detections")
def get_detections():
    """Return all detection history across all cameras."""
    from utils.detector import get_tracker
    return get_tracker().get_all_history()


@router.get("/detections/{camera_id}")
def get_camera_detections(camera_id: str):
    """Return detection history for a specific camera."""
    from utils.detector import get_tracker
    return get_tracker().get_history(camera_id)


@router.get("/summary")
def get_summary():
    """Return object count summary across all cameras."""
    from utils.detector import get_tracker
    history = get_tracker().get_all_history()
    summary = {}
    for cam_id, objects in history.items():
        cam_summary = {}
        for obj_id, info in objects.items():
            cls = info["class"]
            if cls not in cam_summary:
                cam_summary[cls] = {"count": 0, "total_appearances": 0}
            cam_summary[cls]["count"] += 1
            cam_summary[cls]["total_appearances"] += info["appearances"]
        summary[cam_id] = cam_summary
    return summary
