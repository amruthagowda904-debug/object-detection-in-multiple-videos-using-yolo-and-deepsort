"""
Detection Engine — YOLO + DeepSORT
===================================
Uses YOLOv8 (ultralytics) for detection and deep_sort_realtime for tracking.

Install:
    pip install ultralytics deep-sort-realtime opencv-python
"""

import cv2
import os
import numpy as np
from datetime import datetime
from typing import Generator, List, Dict, Any
import threading

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("Warning: ultralytics not installed. Install with: pip install ultralytics")

try:
    from deep_sort_realtime.deepsort_tracker import DeepSort
    DEEPSORT_AVAILABLE = True
except ImportError:
    DEEPSORT_AVAILABLE = False
    print("Warning: deep_sort_realtime not installed. Install with: pip install deep-sort-realtime")


# COCO class names that we care about
TRACKED_CLASSES = {
    0:  "person",
    1:  "bicycle",
    2:  "car",
    3:  "motorcycle",
    5:  "bus",
    6:  "train",
    7:  "truck",
    14: "bird",
    15: "cat",
    16: "dog",
    17: "horse",
}

# Color palette for drawing (BGR)
CLASS_COLORS = {
    "person":     (0, 255, 0),
    "car":        (255, 0, 0),
    "bicycle":    (0, 165, 255),
    "motorcycle": (0, 165, 255),
    "bus":        (255, 255, 0),
    "train":      (255, 0, 255),
    "truck":      (0, 0, 255),
    "bird":       (255, 165, 0),
    "cat":        (255, 192, 203),
    "dog":        (165, 42, 42),
}


class ObjectTracker:
    """
    Wraps YOLOv8 + DeepSORT for multi-object detection and tracking.
    """

    def __init__(self, model_size: str = "yolov8n.pt", confidence: float = 0.4):
        self.confidence  = confidence
        self.model       = None
        self.tracker     = None
        self.model_size  = model_size
        self._load_models()

        # Per-camera state
        self.object_history: Dict[str, Dict[int, dict]] = {}
        self._lock = threading.Lock()

    def _load_models(self):
        if YOLO_AVAILABLE:
            self.model = YOLO(self.model_size)
            print(f"YOLO model loaded: {self.model_size}")
        if DEEPSORT_AVAILABLE:
            self.tracker = DeepSort(max_age=30, n_init=3, max_cosine_distance=0.4)
            print("DeepSORT tracker initialised")

    def _init_camera(self, camera_id: str):
        if camera_id not in self.object_history:
            self.object_history[camera_id] = {}

    def process_frame(
        self,
        frame: np.ndarray,
        camera_id: str = "cam_1"
    ) -> Dict[str, Any]:
        """
        Run YOLO detection + DeepSORT tracking on a single frame.
        Returns annotated frame and structured detection data.
        """
        self._init_camera(camera_id)
        detections   = []
        tracked_objs = []

        if self.model is not None:
            results = self.model(frame, verbose=False)[0]
            for box in results.boxes:
                cls_id = int(box.cls[0])
                if cls_id not in TRACKED_CLASSES:
                    continue
                conf = float(box.conf[0])
                if conf < self.confidence:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                w, h = x2 - x1, y2 - y1
                detections.append(([x1, y1, w, h], conf, TRACKED_CLASSES[cls_id]))
        else:
            h_f, w_f = frame.shape[:2]
            detections.append(([50, 50, 100, 200], 0.9, "person"))

        # DeepSORT tracking
        if self.tracker is not None and detections:
            tracks = self.tracker.update_tracks(detections, frame=frame)
            for track in tracks:
                if not track.is_confirmed():
                    continue
                track_id = track.track_id
                ltrb     = track.to_ltrb()
                cls_name = track.det_class if hasattr(track, "det_class") else "object"
                x1, y1, x2, y2 = map(int, ltrb)

                tracked_objs.append({
                    "id":        track_id,
                    "class":     cls_name,
                    "bbox":      [x1, y1, x2 - x1, y2 - y1],
                    "camera_id": camera_id,
                    "timestamp": datetime.utcnow().isoformat(),
                })

                with self._lock:
                    if track_id not in self.object_history[camera_id]:
                        self.object_history[camera_id][track_id] = {
                            "class":       cls_name,
                            "appearances": 1,
                            "first_seen":  datetime.utcnow().isoformat(),
                            "last_seen":   datetime.utcnow().isoformat(),
                        }
                    else:
                        self.object_history[camera_id][track_id]["appearances"] += 1
                        self.object_history[camera_id][track_id]["last_seen"] = (
                            datetime.utcnow().isoformat()
                        )

                color = CLASS_COLORS.get(cls_name, (0, 255, 255))
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                label = f"ID:{track_id} {cls_name}"
                cv2.putText(
                    frame, label, (x1, y1 - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
                )
        else:
            for det in detections:
                bbox, conf, cls_name = det
                x, y, w, h = bbox
                color = CLASS_COLORS.get(cls_name, (0, 255, 255))
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(
                    frame, f"{cls_name} {conf:.2f}", (x, y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
                )

        counts: Dict[str, int] = {}
        for obj in tracked_objs:
            counts[obj["class"]] = counts.get(obj["class"], 0) + 1

        return {
            "frame":     frame,
            "tracked":   tracked_objs,
            "counts":    counts,
            "camera_id": camera_id,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def process_image(
        self,
        image_path: str,
        camera_id: str = "image"
    ) -> Dict[str, Any]:
        """Process a single image with YOLO and draw bounding boxes."""
        # Try to read image
        abs_path = os.path.abspath(image_path)
        frame = cv2.imread(abs_path)
        if frame is None:
            frame = cv2.imread(image_path)
        if frame is None:
            raise ValueError(f"Cannot read image: {image_path}")

        self._init_camera(camera_id)
        tracked_objs = []

        if self.model is not None:
            results = self.model(abs_path, verbose=False)[0]
            for i, box in enumerate(results.boxes):
                cls_id = int(box.cls[0])
                if cls_id not in TRACKED_CLASSES:
                    continue
                conf = float(box.conf[0])
                if conf < self.confidence:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cls_name = TRACKED_CLASSES[cls_id]
                color    = CLASS_COLORS.get(cls_name, (0, 255, 255))

                # Draw bounding box and label
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                label = f"{cls_name} {conf:.2f}"
                cv2.putText(
                    frame, label, (x1, max(y1 - 8, 10)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
                )

                obj_id = i + 1
                tracked_objs.append({
                    "id":        obj_id,
                    "class":     cls_name,
                    "bbox":      [x1, y1, x2 - x1, y2 - y1],
                    "camera_id": camera_id,
                    "timestamp": datetime.utcnow().isoformat(),
                })

                # Update history
                with self._lock:
                    if obj_id not in self.object_history[camera_id]:
                        self.object_history[camera_id][obj_id] = {
                            "class":       cls_name,
                            "appearances": 1,
                            "first_seen":  datetime.utcnow().isoformat(),
                            "last_seen":   datetime.utcnow().isoformat(),
                        }

        counts: Dict[str, int] = {}
        for obj in tracked_objs:
            counts[obj["class"]] = counts.get(obj["class"], 0) + 1

        return {
            "frame":     frame,
            "tracked":   tracked_objs,
            "counts":    counts,
            "camera_id": camera_id,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def process_video(
        self,
        video_path: str,
        camera_id: str = "upload"
    ) -> Generator[Dict[str, Any], None, None]:
        """Process a video file frame by frame, yielding results."""
        cap = cv2.VideoCapture(video_path)
        frame_num = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            result = self.process_frame(frame, camera_id)
            result["frame_number"] = frame_num
            frame_num += 1
            yield result

        cap.release()

    def get_history(self, camera_id: str) -> Dict[int, dict]:
        return self.object_history.get(camera_id, {})

    def get_all_history(self) -> Dict[str, Dict[int, dict]]:
        return self.object_history


# Singleton tracker instance
_tracker_instance: ObjectTracker = None


def get_tracker() -> ObjectTracker:
    global _tracker_instance
    if _tracker_instance is None:
        _tracker_instance = ObjectTracker()
    return _tracker_instance