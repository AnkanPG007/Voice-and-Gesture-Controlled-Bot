---
title: Robot Car Backend
emoji: 🤖
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
---

# Voice-Controlled Robot Car - Backend

Phone web page (speech-to-text) → **this backend** → Blynk Cloud → ESP8266 car.

(The block at the very top of this file is the Hugging Face Space settings. Keep it.)

## Files

| File | What it does |
|---|---|
| `main.py` | The API (FastAPI), logging, serves the web page |
| `blynk_client.py` | Sends the number to Blynk V0 (timeout 2 s, DRY_RUN support) |
| `robot_brain.py`, `robot_command_model.joblib` | From your teammate. **Do not edit.** |
| `web/` | Teammate's web page (`index.html` etc.). A placeholder is included |
| `requirements.txt` | Libraries. **Fix the scikit-learn version!** |
| `.env.example` | Template for your private `.env` |
| `Dockerfile` | How Hugging Face builds and runs it |

## Endpoints

| Method | URL | Body | Result |
|---|---|---|---|
| POST | `/api/command` | `{"text":"go forward"}` | `{"intent","sure","reason","sent"}`; IGNORE is never sent |
| POST | `/api/stop` | none | STOP sent now, up to 3 tries → `{"intent":"STOP","sent":true}` |
| POST | `/api/button` | `{"intent":"TURN_LEFT"}` | Sends directly, no model. Unknown name → HTTP 400 |
| GET | `/api/health` | none | `{"ok":true}` |
| GET | `/` | | The web page from `./web` |

Intent numbers on Blynk **V0**: STOP=0, GO_FORWARD=1, GO_BACKWARD=2, TURN_LEFT=3, TURN_RIGHT=4, TURN_AROUND=5, SPEED_UP=6, SLOW_DOWN=7.

In `DRY_RUN=1` mode, `sent` shows `true` even though nothing went to Blynk (so the web page can be tested). The console prints `[DRY RUN]` so you can tell.

---

## 1. Run it on your laptop

1. Install Python 3.11 (from python.org). Check: `python --version`.
2. Make a project folder and put **all these files** in it, plus your teammate's `robot_brain.py` and `robot_command_model.joblib`.
3. Open a terminal in that folder and create a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. **Fix scikit-learn first.** Ask your teammate to run
   `python -c "import sklearn, joblib, numpy; print(sklearn.__version__, joblib.__version__, numpy.__version__)"`
   and put exactly those versions in `requirements.txt`. (If `robot_brain.py` imports pandas or anything else, add it too.)
5. `pip install -r requirements.txt`
6. Copy `.env.example` to `.env` (Windows: `copy .env.example .env`). Leave `DRY_RUN=1` for now.
7. Start the server: `uvicorn main:app --reload --port 7860`
8. Open `http://localhost:7860` (the page) or `http://localhost:7860/docs` (a built-in page where you can click and test every endpoint).

You should see `[STARTUP] RobotBrain loaded OK` in the terminal. Stop the server with Ctrl+C.

**Real car test:** put your real `BLYNK_SERVER` and `BLYNK_TOKEN` in `.env`, set `DRY_RUN=0`, restart.

## 2. Test with curl

Mac/Linux/Git Bash:

```
curl http://localhost:7860/api/health

curl -X POST http://localhost:7860/api/command -H "Content-Type: application/json" -d '{"text":"go forward please"}'

curl -X POST http://localhost:7860/api/command -H "Content-Type: application/json" -d '{"text":"what is the weather"}'

curl -X POST http://localhost:7860/api/stop

curl -X POST http://localhost:7860/api/button -H "Content-Type: application/json" -d '{"intent":"TURN_LEFT"}'

curl -i -X POST http://localhost:7860/api/button -H "Content-Type: application/json" -d '{"intent":"DANCE"}'
```

The last one must return `400`. 

Windows Command Prompt: use `curl.exe` and escape the quotes:

```
curl.exe -X POST http://localhost:7860/api/command -H "Content-Type: application/json" -d "{\"text\":\"go forward please\"}"
curl.exe -X POST http://localhost:7860/api/button -H "Content-Type: application/json" -d "{\"intent\":\"TURN_LEFT\"}"
```

For the hosted version, replace `http://localhost:7860` with your Space link (`https://USERNAME-SPACENAME.hf.space`).

Also check that nothing is sent for IGNORE: with `DRY_RUN=1` the terminal must NOT print `[DRY RUN] would send` for "what is the weather".

## 3. Test sentences (15)

Send each to `/api/command`. These are the intents we *expect*; if your teammate's model disagrees, write the case down and tell them (do not edit the model yourself).

| # | Sentence | Expected intent |
|---|---|---|
| 1 | go forward | GO_FORWARD |
| 2 | move ahead please | GO_FORWARD |
| 3 | come back | GO_BACKWARD |
| 4 | go backward | GO_BACKWARD |
| 5 | turn left | TURN_LEFT |
| 6 | turn right please | TURN_RIGHT |
| 7 | turn around | TURN_AROUND |
| 8 | go faster | SPEED_UP |
| 9 | slow down | SLOW_DOWN |
| 10 | stop | STOP |
| 11 | don't move | STOP |
| 12 | stop and turn left | STOP (stop words win) |
| 13 | what is the weather | IGNORE |
| 14 | hello how are you | IGNORE |
| 15 | go forward, then say "repeat that" in the next request | GO_FORWARD (repeat gives the previous command) |

---

## 4. Blynk setup (ask your teammate to confirm)

- The Template needs a datastream on **V0**: type Integer, min 0, max 7.
- `BLYNK_SERVER` is the server of your Blynk region (shown at the top of the Blynk console, e.g. `blr1.blynk.cloud`). Only the host name, no `https://`.
- `BLYNK_TOKEN` is in Blynk: your device → Device Info → Auth Token.
- The free plan has a monthly message limit. This backend only calls Blynk when a real command is sent. IGNORE and `/api/health` use zero messages. Tell the web page teammate not to poll.

---

## 5. Deploy to a free Hugging Face Space

### A. Create the account and Space
1. Go to https://huggingface.co/join, sign up, and verify your email.
2. Click your profile picture → **New Space** (or go to https://huggingface.co/new-space).
3. Fill in:
   - **Space name:** `robot-car` (any name)
   - **License:** anything (e.g. MIT)
   - **Select the Space SDK:** **Docker** → **Blank**
   - **Space hardware:** **CPU basic · 2 vCPU · 16 GB · Free**
   - **Visibility:** Public is simplest (a Private Space link needs a login token, which breaks the phone page)
4. Click **Create Space**.

### B. Upload the files
1. In your new Space, open the **Files** tab → **Add file** → **Upload files**.
2. Upload: `README.md`, `Dockerfile`, `main.py`, `blynk_client.py`, `requirements.txt`, `robot_brain.py`, `robot_command_model.joblib`, `.gitignore`.
3. Upload the `web` folder with its files: drag the whole folder into the upload box, or upload files with the path `web/index.html`. (Check afterwards in the Files tab that `web/index.html` exists.)
4. **Do NOT upload `.env` or `logs.csv`.**
5. Write a short commit message and click **Commit changes to main**.

If the `.joblib` file is bigger than 10 MB and the browser uploader complains, use the git method in section D, after running `git lfs install` and `git lfs track "*.joblib"`.

### C. Set the secrets (before or right after the first build)
1. Open the Space → **Settings** (top right).
2. Scroll to **Variables and secrets**.
3. Click **New secret**: Name `BLYNK_SERVER`, Value e.g. `blr1.blynk.cloud` → Save.
4. **New secret**: Name `BLYNK_TOKEN`, Value your token → Save.
5. Optional: **New variable** (not secret) `DRY_RUN` = `1` to test without the car. Delete it or set it to `0` for the real demo.
6. Changing secrets restarts the Space. Wait until the status says **Running**.

### D. Watch the build and open it
1. Go to the **App** tab. You see "Building" (1 to 3 minutes), then your page appears.
2. If it fails, open **Logs** (top of the Space, "Container" logs) and read the red error. Typical: wrong scikit-learn version, a missing file in the Dockerfile `COPY`, or a missing library.
3. Your permanent link is `https://USERNAME-SPACENAME.hf.space` (lowercase, e.g. `https://ravi-robot-car.hf.space`). You can also click the **⋮** menu → **Embed this Space** → "Direct URL".
4. Test it: open `https://USERNAME-SPACENAME.hf.space/api/health` in a browser. You must see `{"ok":true}`.

### E. Open on your phone
Type or send yourself the link (WhatsApp, QR code) and open it in Chrome on Android (or Safari on iPhone). Allow the microphone when asked. Microphone speech-to-text needs HTTPS, which the `.hf.space` link provides. Add it to the home screen for quick access.

### F. Waking a sleeping Space
Free Spaces go to sleep after about 2 days (48 h, Hugging Face may change this) without visits. If the link shows "This Space is sleeping":
1. Open the link, or `https://huggingface.co/spaces/USERNAME/SPACENAME`.
2. Click **Restart this Space** / **Wake up**.
3. Wait 1 to 2 minutes until you see **Running**. Your secrets are kept.

**Before the demo:** open `/api/health` 10 minutes early and send one DRY_RUN or STOP test. Don't wake it at the last second.

### G. Update the code later
**Easy way (browser):** Space → **Files** → click a file → **Edit** (pencil) → change → **Commit changes**. Or **Add file → Upload files** to replace one. The Space rebuilds by itself.

**Git way:**
```
git clone https://huggingface.co/spaces/USERNAME/SPACENAME
cd SPACENAME
# copy your changed files in here
git add .
git commit -m "describe the change"
git push
```
When git asks for a password, use a Hugging Face **access token with Write permission** (Profile → Settings → Access Tokens → New token → Write). Never put the Blynk token in any file.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `sent: false` and `[BLYNK ERROR] ... not set` | Secrets missing or misspelled (`BLYNK_SERVER`, `BLYNK_TOKEN`) |
| `[BLYNK ERROR] HTTP 400` | Wrong token, or wrong server region |
| `[BLYNK ERROR] ... Timeout` | Blynk slow or no internet. For STOP it retries 3 times |
| `RobotBrain could not load` / pickle or version warnings | scikit-learn version differs from training: fix `requirements.txt` |
| `/api/command` returns 503 | Brain failed to load (read the startup logs). `/api/stop` and `/api/button` still work |
| Browser says CORS error | Use the page served by this server, or check the URL is the `.hf.space` link with `https://` |
| `logs.csv` is empty after a restart | Normal. Free Spaces lose files on restart; use the Logs tab for history |
