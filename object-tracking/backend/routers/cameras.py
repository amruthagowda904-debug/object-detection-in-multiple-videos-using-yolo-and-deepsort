"""cameras.py — Camera management"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict

router = APIRouter()

_cameras: Dict[str, dict] = {}


class CameraCreate(BaseModel):
    camera_id:    str
    name:         str
    location:     str
    owner_email:  str = ""
    police_email: str = ""


@router.get("/")
def list_cameras():
    return list(_cameras.values())


@router.post("/")
def add_camera(cam: CameraCreate):
    _cameras[cam.camera_id] = cam.dict()
    return _cameras[cam.camera_id]


@router.delete("/{camera_id}")
def remove_camera(camera_id: str):
    _cameras.pop(camera_id, None)
    return {"deleted": camera_id}


@router.get("/{camera_id}")
def get_camera(camera_id: str):
    if camera_id not in _cameras:
        from fastapi import HTTPException
        raise HTTPException(404, "Camera not found")
    return _cameras[camera_id]
