"""alerts.py — Alert history and email config router"""

from fastapi import APIRouter, Body
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()


class EmailConfig(BaseModel):
    smtp_user:   str
    smtp_pass:   str
    smtp_host:   str = "smtp.gmail.com"
    smtp_port:   int = 587


@router.get("/history")
def get_alert_history():
    """Return all fired alerts in reverse chronological order."""
    from utils.alerts import get_alert_manager
    return get_alert_manager().get_history()


@router.post("/test-email")
def test_email(to: str, camera_id: str = "test"):
    """Send a test alert email."""
    from utils.alerts import send_alert_email
    alert = {
        "type":    "test",
        "class":   "person",
        "count":   1,
        "message": "Test alert from Object Tracking System",
        "camera":  camera_id,
        "time":    "now",
    }
    ok = send_alert_email([to], alert, "Test Camera")
    return {"sent": ok}


@router.post("/configure-email")
def configure_email(config: EmailConfig):
    """Update SMTP credentials at runtime."""
    import utils.alerts as alert_module
    alert_module.SMTP_USER = config.smtp_user
    alert_module.SMTP_PASS = config.smtp_pass
    alert_module.SMTP_HOST = config.smtp_host
    alert_module.SMTP_PORT = config.smtp_port
    return {"status": "updated"}
