"""
Object Tracking System - Main FastAPI Application
=================================================
Project : Object Tracking in Multiple Videos using YOLO and DeepSORT
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn
import os

from routers import upload, stream, alerts, logs, cameras

app = FastAPI(
    title="Object Tracking System",
    description="Multi-camera object tracking using YOLO + DeepSORT",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("static/sounds", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(upload.router,   prefix="/upload",   tags=["Upload"])
app.include_router(stream.router,   prefix="/stream",   tags=["Stream"])
app.include_router(alerts.router,   prefix="/alerts",   tags=["Alerts"])
app.include_router(logs.router,     prefix="/logs",     tags=["Logs"])
app.include_router(cameras.router,  prefix="/cameras",  tags=["Cameras"])

@app.get("/")
def root():
    return {
        "status": "running",
        "project": "Object Tracking System",
        "docs": "/docs"
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
