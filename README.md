# Air Canvas

A real-time gesture drawing studio that lets you draw in the air using your webcam, **Flask**, **OpenCV**, and **MediaPipe Hands**.

## Sample Output

![Air Canvas sample drawing](static/images/demo-drawing.png)

## Features

- **Real-Time Hand Tracking**: Detects your hand via MediaPipe and tracks your index fingertip with an on-screen cursor and live FPS HUD.
- **Scale-Invariant Pinch-to-Draw**: Uses palm-normalized pinch detection with hysteresis so strokes stay steady even as your hand moves closer to or farther from the camera.
- **Smooth, Accurate Strokes**: Velocity-adaptive exponential smoothing and deadband jitter filtering keep slow lines steady and fast strokes responsive, with anti-aliased rendering.
- **Drawing Tools & Palette**:
  - **Pen Mode** with adjustable brush size (`1–50px`) and 10 ink colors (`blue`, `red`, `green`, `yellow`, `orange`, `purple`, `pink`, `cyan`, `white`, `black`).
  - **Eraser Mode** with continuous anti-aliased erasing (`10–100px`).
- **History & Export**: 20-level Undo/Redo (`Ctrl+Z` / `Ctrl+Y`), two-step Clear confirmation (`C`), and one-click PNG export.
- **Studio Web Interface**: Dark workspace UI with live connection status, toast notifications, camera-unavailable retry fallback, `?fx=off` toggle, and `prefers-reduced-motion` support.

## Tech Stack

- **Backend**: Python 3.10, Flask, OpenCV (`opencv-python`), MediaPipe (`0.10.21`), NumPy, Pillow
- **Frontend**: HTML5, CSS3 (custom properties, responsive grid), Vanilla JavaScript (`Fetch API` with timeouts & keyboard shortcuts)

## Getting Started

### Prerequisites

- **Python 3.10** (see [runtime.txt](runtime.txt); required for `mediapipe==0.10.21` legacy `mp.solutions` support)
- A connected webcam

### Installation & Run

```bash
# 1. Create and activate a Python 3.10 virtual environment
py -3.10 -m venv .venv
.\.venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
pip install "mediapipe==0.10.21"

# 3. Start the server
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

## How to Use

1. **Show your hand**: Hold one hand in view of the camera (`Ready` status).
2. **Pinch to draw**: Bring your thumb and index finger together (`Drawing` status) and move your hand to draw.
3. **Release to pause**: Separate your fingers to move the cursor without drawing.
4. **Save**: Click **Save PNG** to download your artwork as `drawing.png`.

## Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `P` | Switch to Pen mode |
| `E` | Switch to Eraser mode |
| `Ctrl + Z` | Undo last stroke |
| `Ctrl + Y` | Redo stroke |
| `C` | Clear canvas (two-step confirmation) |
| `?` | Open keyboard shortcuts modal |

## API Endpoints

| Endpoint | Method | Description |
| --- | --- | --- |
| `/` | `GET` | Main studio web interface |
| `/video_feed` | `GET` | MJPEG live camera + canvas stream |
| `/get_state` | `GET` | Current tool, color, sizes, FPS, and undo/redo state |
| `/change_mode` | `POST` | Switch between `pen` and `eraser` |
| `/change_color` | `POST` | Set active ink color |
| `/change_brush` | `POST` | Set brush size (`1–50`) |
| `/set_eraser_size` | `POST` | Set eraser size (`10–100`) |
| `/undo` / `/redo` | `POST` | Step backward or forward in canvas history |
| `/clear` | `POST` | Reset canvas to white |
| `/save_image` | `GET` | Download current canvas as `drawing.png` |

## Project Structure

```text
Air-Canva/
├── app.py               # Flask routes, validation, and MJPEG streaming
├── finger_canvas.py     # Camera capture, MediaPipe tracking, smoothing, and canvas state
├── templates/
│   └── index.html       # Studio UI layout and shortcuts modal
├── static/
│   ├── css/style.css    # Dark studio theme, responsive layout, spotlight effect
│   └── js/script.js     # API client, keyboard shortcuts, toasts, and UI state sync
├── requirements.txt     # Python dependencies
└── runtime.txt          # Python runtime version
```
