"""
blynk_client.py
---------------
The ONLY file that talks to Blynk Cloud.
It turns an intent name (like "GO_FORWARD") into a number and writes it to
datastream V0 using Blynk's HTTPS API:

    GET https://<BLYNK_SERVER>/external/api/update?token=<TOKEN>&v0=<number>

Settings come from environment variables (a .env file locally, Secrets on Hugging Face):
    BLYNK_SERVER  e.g. blr1.blynk.cloud   (the server shown in your Blynk console)
    BLYNK_TOKEN   the device auth token   (NEVER put this in code or git)
    DRY_RUN       set to 1 to skip the real Blynk call (for testing without the car)
"""

import os
import time

import requests

# Intent name -> number the Arduino car code understands on V0.
# (IGNORE is NOT here on purpose: IGNORE never goes to the car.)
INTENT_TO_NUMBER = {
    "STOP": 0,
    "GO_FORWARD": 1,
    "GO_BACKWARD": 2,
    "TURN_LEFT": 3,
    "TURN_RIGHT": 4,
    "TURN_AROUND": 5,
    "SPEED_UP": 6,
    "SLOW_DOWN": 7,
}


def send_intent(intent: str, attempts: int = 1) -> bool:
    """
    Send one intent to the car through Blynk.
    attempts = how many times to try if Blynk fails (STOP uses 3).
    Returns True if Blynk accepted it (or DRY_RUN is on), False otherwise.
    """
    number = INTENT_TO_NUMBER[intent]

    # --- DRY RUN: do everything except the real Blynk call ---
    if os.getenv("DRY_RUN", "0").strip() == "1":
        print(f"[DRY RUN] would send {intent} (V0={number}) to Blynk")
        return True

    # --- Read settings (at call time, so changes to env are always picked up) ---
    server = os.getenv("BLYNK_SERVER", "").strip()
    token = os.getenv("BLYNK_TOKEN", "").strip()
    # Be forgiving if someone pasted "https://blr1.blynk.cloud/" instead of "blr1.blynk.cloud"
    server = server.replace("https://", "").replace("http://", "").rstrip("/")

    if not server or not token:
        print("[BLYNK ERROR] BLYNK_SERVER or BLYNK_TOKEN is not set. "
              "Set them in .env (local) or Space Secrets (Hugging Face).")
        return False

    url = f"https://{server}/external/api/update"
    params = {"token": token, "v0": number}

    for attempt in range(1, attempts + 1):
        try:
            response = requests.get(url, params=params, timeout=2)  # 2 second timeout
            if response.status_code == 200:
                print(f"[BLYNK OK] sent {intent} (V0={number})")
                return True
            # Blynk answered but refused (e.g. 400 = bad token, 404 = device/pin problem)
            print(f"[BLYNK ERROR] attempt {attempt}/{attempts}: HTTP {response.status_code} "
                  f"from {server} (check token / server / datastream V0)")
        except requests.exceptions.RequestException as error:
            # NOTE: we print only the error TYPE, never the error text,
            # because the text contains the full URL with your secret token.
            print(f"[BLYNK ERROR] attempt {attempt}/{attempts}: "
                  f"{type(error).__name__} (timeout or no connection)")

        if attempt < attempts:
            time.sleep(0.2)  # short pause before retrying

    return False
