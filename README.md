# Object Tracking in Multiple Videos using YOLO and DeepSORT

A complete real-time object detection and tracking system with alerting capabilities.

## Features

- Detect: Person, Car, Bike, Bicycle, Bus, Train, Truck and more
- Track objects across frames with unique IDs using DeepSORT
- Upload images or videos for detection
- Connect live cameras (webcam / IP camera / CCTV)
- Sound alert when threat detected
- Email alert to camera owner and police station
- Track how many times each object appears on each camera
- Live MJPEG stream from each camera
- Dashboard showing all cameras, counts, and alert history

---

## Project Structure

```
object-tracking/
├── backend/
│   ├── main.py              ← FastAPI app entry point
│   ├── requirements.txt     ← Python dependencies
│   ├── routers/
│   │   ├── upload.py        ← Image/video upload & detection
│   │   ├── stream.py        ← Live camera MJPEG streaming
│   │   ├── alerts.py        ← Alert history & email config
│   │   ├── logs.py          ← Detection logs & summaries
│   │   └── cameras.py       ← Camera CRUD
│   ├── utils/
│   │   ├── detector.py      ← YOLO + DeepSORT engine
│   │   └── alerts.py        ← Email + sound alert system
│   └── models/
│       └── database.py      ← SQLAlchemy models
└── frontend/
    ├── src/
    │   ├── App.tsx           ← Complete React dashboard
    │   ├── main.tsx
    │   └── index.css
    ├── index.html
    ├── package.json
    └── vite.config.ts
```

---

## Setup Instructions

### Step 1 — Backend

```bash
cd backend

python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt

# Start the server
uvicorn main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### Step 2 — Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard at: http://localhost:3000

---

## How to Use

### Upload a Photo or Video
1. Go to **Upload** tab
2. Select an image (JPG/PNG) or video (MP4/AVI)
3. Enter Camera ID and alert emails
4. Click **Upload & Detect**
5. See annotated results with bounding boxes and object counts

### Connect a Live Camera
1. Go to **Cameras** tab
2. Click **Add Camera**
   - Source: `0` for webcam, or RTSP URL for IP camera
   - Enter owner and police emails
3. Click **Start**
4. Click **Live Feed ↗** to watch the MJPEG stream

### Configure Email Alerts
1. Go to **Alerts** tab
2. Enter your Gmail address and App Password
   - To get App Password: Gmail → Security → 2FA → App Passwords
3. Click **Save Email Config**
4. Use **Send Test Email** to verify

### View Tracking Logs
1. Go to **Logs** tab
2. See object count summary per camera
3. See tracking history — which object ID appeared how many times

---

## Alert Rules (Threat Detection)

| Rule | Trigger | Action |
|---|---|---|
| Crowd | 5+ persons detected | Sound + Email |
| Intrusion | Person in restricted zone | Sound + Email |
| Multiple vehicles | 3+ cars | Sound + Email |
| Loitering | 2+ persons for 30s | Sound + Email |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Object Detection | YOLOv8 (ultralytics) |
| Object Tracking | DeepSORT (deep_sort_realtime) |
| Backend | Python FastAPI |
| Video Processing | OpenCV |
| Email | Gmail SMTP (smtplib) |
| Sound | pygame |
| Frontend | React + TypeScript + Vite |
| Database | SQLite + SQLAlchemy |
