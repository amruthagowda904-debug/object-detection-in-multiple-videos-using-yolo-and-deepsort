"""
Alert System
============
Handles:
  - Sound alerts (pygame / playsound)
  - Email alerts via Gmail SMTP
  - Threat detection logic (loitering, crowd, intrusion)
"""

import smtplib
import threading
import os
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import cv2
import numpy as np

# ── Config (override via environment variables or .env) ────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST",     "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER",     "your_email@gmail.com")
SMTP_PASS     = os.getenv("SMTP_PASS",     "your_app_password")
ALERT_COOLDOWN_SECONDS = 60   # Don't repeat same alert within this window


# ── Threat Rules ──────────────────────────────────────────────────────────────

class ThreatDetector:
    """
    Stateful threat detector — tracks object counts and timing per camera.
    """

    RULES = {
        "crowd":      {"class": "person",   "count": 5,  "message": "Crowd detected"},
        "intrusion":  {"class": "person",   "count": 1,  "message": "Person detected in restricted zone"},
        "vehicle":    {"class": "car",      "count": 3,  "message": "Multiple vehicles detected"},
        "loitering":  {"class": "person",   "count": 2,  "duration": 30, "message": "Loitering detected"},
    }

    def __init__(self):
        self._last_alert:  Dict[str, datetime] = {}
        self._first_seen:  Dict[str, Dict[str, datetime]] = {}

    def _can_alert(self, key: str) -> bool:
        last = self._last_alert.get(key)
        if last is None:
            return True
        return (datetime.utcnow() - last).seconds >= ALERT_COOLDOWN_SECONDS

    def check(self, camera_id: str, counts: Dict[str, int]) -> List[dict]:
        """
        Evaluate current frame counts against threat rules.
        Returns list of triggered alerts.
        """
        triggered = []
        for rule_name, rule in self.RULES.items():
            cls    = rule["class"]
            limit  = rule["count"]
            count  = counts.get(cls, 0)

            if count >= limit:
                key = f"{camera_id}_{rule_name}"
                if self._can_alert(key):
                    self._last_alert[key] = datetime.utcnow()
                    triggered.append({
                        "type":    rule_name,
                        "class":   cls,
                        "count":   count,
                        "message": rule["message"],
                        "camera":  camera_id,
                        "time":    datetime.utcnow().isoformat(),
                    })
        return triggered


# ── Sound Alert ───────────────────────────────────────────────────────────────

def play_alert_sound(sound_file: Optional[str] = None):
    """Play alert sound in a background thread."""
    def _play():
        try:
            import pygame
            pygame.mixer.init()
            if sound_file and os.path.exists(sound_file):
                pygame.mixer.music.load(sound_file)
            else:
                # Generate a simple beep using pygame
                pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
                duration   = 1.0
                frequency  = 880
                sample_rate = 44100
                n_samples  = int(sample_rate * duration)
                buf        = np.zeros((n_samples, 2), dtype=np.int16)
                max_amp    = 2 ** 15 - 1
                for i in range(n_samples):
                    t = i / sample_rate
                    val = int(max_amp * 0.5 * np.sin(2 * np.pi * frequency * t))
                    buf[i][0] = val
                    buf[i][1] = val
                sound = pygame.sndarray.make_sound(buf)
                sound.play()
                pygame.time.wait(int(duration * 1000))
        except Exception as e:
            print(f"[Sound Alert] Could not play sound: {e}")
            # Fallback: print bell character
            print("\a")

    t = threading.Thread(target=_play, daemon=True)
    t.start()


# ── Email Alert ───────────────────────────────────────────────────────────────

def send_alert_email(
    to_emails: List[str],
    alert: dict,
    camera_name: str = "Camera",
    frame: Optional[np.ndarray] = None
) -> bool:
    """
    Send alert email with optional snapshot attachment.
    Returns True if email was sent successfully.
    """
    if not to_emails or SMTP_USER == "your_email@gmail.com":
        print(f"[Email Alert] Email not configured. Alert: {alert['message']}")
        return False

    try:
        msg = MIMEMultipart("related")
        msg["Subject"] = f"[ALERT] {alert['message']} — {camera_name}"
        msg["From"]    = SMTP_USER
        msg["To"]      = ", ".join(to_emails)

        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        html = f"""
        <html><body style="font-family:Arial,sans-serif;color:#222;">
          <div style="background:#c0392b;color:#fff;padding:16px;border-radius:8px 8px 0 0;">
            <h2 style="margin:0;">⚠️ Security Alert</h2>
          </div>
          <div style="border:1px solid #ddd;padding:20px;border-radius:0 0 8px 8px;">
            <p><b>Alert type:</b> {alert['type'].title()}</p>
            <p><b>Message:</b> {alert['message']}</p>
            <p><b>Camera:</b> {camera_name} (ID: {alert['camera']})</p>
            <p><b>Object:</b> {alert['count']} × {alert['class']}</p>
            <p><b>Time:</b> {timestamp}</p>
            {'<p><img src="cid:snapshot" style="max-width:600px;border-radius:6px;"></p>' if frame is not None else ''}
            <hr>
            <p style="color:#888;font-size:12px;">Object Tracking System — automated alert</p>
          </div>
        </body></html>
        """

        msg.attach(MIMEText(html, "html"))

        # Attach snapshot if available
        if frame is not None:
            _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            img_attachment = MIMEImage(buffer.tobytes(), name="snapshot.jpg")
            img_attachment.add_header("Content-ID", "<snapshot>")
            msg.attach(img_attachment)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(SMTP_USER, SMTP_PASS)
            smtp.sendmail(SMTP_USER, to_emails, msg.as_string())

        print(f"[Email Alert] Sent to {to_emails}")
        return True

    except Exception as e:
        print(f"[Email Alert] Failed: {e}")
        return False


# ── Unified Alert Handler ─────────────────────────────────────────────────────

class AlertManager:
    """
    Central alert manager — call handle() after every frame.
    """

    def __init__(self):
        self.detector      = ThreatDetector()
        self.alert_history: List[dict] = []
        self._sound_file   = None

    def set_sound_file(self, path: str):
        self._sound_file = path

    def handle(
        self,
        camera_id: str,
        counts: Dict[str, int],
        to_emails: List[str],
        camera_name: str = "Camera",
        frame: Optional[np.ndarray] = None
    ) -> List[dict]:
        """
        Check for threats and trigger alerts.
        Returns list of alerts that fired.
        """
        alerts = self.detector.check(camera_id, counts)

        for alert in alerts:
            self.alert_history.append(alert)

            # Sound alert (non-blocking)
            play_alert_sound(self._sound_file)

            # Email alert (non-blocking)
            threading.Thread(
                target=send_alert_email,
                args=(to_emails, alert, camera_name, frame),
                daemon=True
            ).start()

            print(f"[ALERT] Camera={camera_id} | {alert['message']} | {alert['count']} {alert['class']}")

        return alerts

    def get_history(self) -> List[dict]:
        return list(reversed(self.alert_history))


# Singleton
_alert_manager: AlertManager = None

def get_alert_manager() -> AlertManager:
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager
