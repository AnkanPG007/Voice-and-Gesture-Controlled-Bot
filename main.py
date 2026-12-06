"""
main.py
-------
FastAPI backend for the voice-controlled robot car.

Flow:  phone web page -> this server -> Blynk Cloud -> ESP8266 car

Run locally:   uvicorn main:app --reload --port 7860
"""

import csv
import os
import threading
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # reads the local .env file (does nothing on Hugging Face, that's fine)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import blynk_client
from blynk_client import INTENT_TO_NUMBER

BASE_DIR = Path(__file__).parent
LOG_FILE = BASE_DIR / "logs.csv"
log_lock = threading.Lock()  # so two requests never write to the CSV at the same moment

# ---------------------------------------------------------------------------
# Load the brain ONCE when the server starts, then reuse it for every request.
# If loading fails, the server still starts so /api/stop and /api/button keep working.
# ---------------------------------------------------------------------------
brain = None
try:
    from robot_brain import RobotBrain

    brain = RobotBrain(str(BASE_DIR / "robot_command_model.joblib"), threshold=0.70)
    print("[STARTUP] RobotBrain loaded OK")
except Exception as error:
    print(f"[STARTUP ERROR] Could not load RobotBrain: {error!r}")
    print("[STARTUP ERROR] /api/command will not work. Check robot_brain.py, "
          "the .joblib file, and that scikit-learn version matches training.")

if os.getenv("DRY_RUN", "0").strip() == "1":
    print("[STARTUP] DRY_RUN=1  -> Blynk will NOT be called")

app = FastAPI(title="Robot Car Backend")

# Allow a web page opened from localhost (or anywhere) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request bodies
# ---------------------------------------------------------------------------
class CommandBody(BaseModel):
    text: str = Field(..., max_length=300)  # what the speech-to-text heard


class ButtonBody(BaseModel):
    intent: str  # e.g. "TURN_LEFT"


# ---------------------------------------------------------------------------
# Logging: console (shows in Hugging Face logs) + logs.csv (lost on restart!)
# ---------------------------------------------------------------------------
def log_request(endpoint, text, intent, sure, reason, sent):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{now}] {endpoint} text={text!r} intent={intent} sure={sure} "
          f"reason={reason!r} sent={sent}")
    try:
        with log_lock:
            is_new_file = not LOG_FILE.exists()
            with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if is_new_file:
                    writer.writerow(["time", "endpoint", "text", "intent", "sure", "reason", "sent"])
                writer.writerow([now, endpoint, text, intent, sure, reason, sent])
    except Exception as error:
        # A logging problem must never stop the car from being controlled.
        print(f"[LOG WARNING] could not write logs.csv: {error!r}")


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/command")
def command(body: CommandBody):
    """Voice text -> brain -> (maybe) car."""
    if brain is None:
        raise HTTPException(status_code=503, detail="Brain is not loaded. Check server logs.")

    text = body.text.strip()
    intent, sure, reason = brain.predict(text)
    sure = round(float(sure), 3)  # plain Python number so JSON works

    sent = False
    if intent in INTENT_TO_NUMBER:
        sent = blynk_client.send_intent(intent)  # real command -> send it
    elif intent != "IGNORE":
        print(f"[WARNING] brain returned unknown intent {intent!r}; nothing sent")
    # IGNORE -> nothing is sent to the car (and no Blynk message is used)

    log_request("/api/command", text, intent, sure, reason, sent)
    return {"intent": intent, "sure": sure, "reason": reason, "sent": sent}


@app.post("/api/stop")
def stop():
    """Emergency stop: sends STOP right away, retries up to 3 times."""
    sent = blynk_client.send_intent("STOP", attempts=3)
    log_request("/api/stop", "", "STOP", 1.0, "stop button", sent)
    return {"intent": "STOP", "sent": sent}


@app.post("/api/button")
def button(body: ButtonBody):
    """Send an intent directly (no model). Used by on-screen buttons."""
    intent = body.intent.strip().upper()
    if intent not in INTENT_TO_NUMBER:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown intent {body.intent!r}. Allowed: {list(INTENT_TO_NUMBER)}",
        )
    sent = blynk_client.send_intent(intent)
    log_request("/api/button", "", intent, 1.0, "button press", sent)
    return {"intent": intent, "sent": sent}


# ---------------------------------------------------------------------------
# Serve the teammate's web page from ./web at "/"
# IMPORTANT: this must stay LAST, otherwise it would hide the /api routes.
# ---------------------------------------------------------------------------
WEB_DIR = BASE_DIR / "web"
WEB_DIR.mkdir(exist_ok=True)
app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
