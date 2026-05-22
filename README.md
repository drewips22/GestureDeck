# 🧠 GestureDeck AI

### AI-Powered Touchless Stream & Productivity Controller

Sistem kontrol komputer realtime menggunakan gesture tangan, gerakan dinamis, dan ekspresi wajah untuk menggantikan Stream Deck fisik.

---

## ✨ Features

### 🖐️ Static Gestures
- ✌️ Peace, 👍 Thumbs Up, ☝️ One Finger, 👋 Wave, ✊ Fist, 🤟 Rock, 🤙 Call Me

### 👋 Dynamic Gestures
- 👈👉 Swipe (4 arah) — Media/volume control
- ⭕ Circle — Screenshot
- 🤏 Pinch In/Out — Mute/Play-Pause

### 🤖 Face Expressions
- 😊 Smile, 😑 Blink, 😮 Mouth Open, 😉 Wink, 🤨 Eyebrow Raise

### ⚡ Gesture Combos
- Urutan gesture dalam waktu tertentu = aksi spesial
- Contoh: Peace → Fist = Quick Mute

### 🎬 Integrations
- **OBS Studio** — Switch scene, toggle mic, start/stop recording
- **Keyboard Macros** — Press key, hotkey combos
- **Soundboard** — Play sound effects via pygame
- **System Control** — Volume, media playback, brightness, screenshot, lock screen

### 📊 Dashboard
- Live camera feed dengan overlay
- Realtime gesture/confidence/FPS via WebSocket
- Finger state visualization
- Activity logs
- Full gesture configuration panel
- Profile management
- Settings panel (face detection, dynamic gestures, thresholds)

### 👤 Profile System
- Multiple konfigurasi (Gaming, Streaming, Productivity)
- Switch antar profile dari dashboard
- Create/delete/rename profiles

### 🔗 Macro Sequences
- Satu gesture trigger serangkaian aksi berurutan
- Delay antar step yang bisa dikonfigurasi

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Vision AI | MediaPipe Hands & Face Mesh |
| Camera | OpenCV |
| Backend | FastAPI + Uvicorn |
| Frontend | HTML/CSS/JS (Dark Mode + Glassmorphism) |
| Macros | PyAutoGUI |
| Sound | Pygame Mixer |
| System | pycaw (volume), WMI (brightness) |
| OBS | obsws-python (WebSocket v5) |
| Realtime | WebSocket |

---

## 🚀 Quick Start

### 1. Setup Virtual Environment
```bash
cd GestureDeckAI
python -m venv venv
venv\Scripts\activate   # Windows
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run
```bash
python app.py
```

### 4. Open Dashboard
Buka browser di: **http://localhost:8000**

---

## 🎮 Default Gesture Controls

| Gesture | Emoji | Default Action |
|---------|-------|----------------|
| Peace | ✌️ | Switch OBS Scene |
| Thumbs Up | 👍 | Play Sound |
| One Finger | ☝️ | Toggle Mic |
| Open Hand | 👋 | Start Recording |
| Fist | ✊ | Stop Recording |
| Rock | 🤟 | Press F1 |
| Swipe Left | 👈 | Previous Track |
| Swipe Right | 👉 | Next Track |
| Swipe Up | 👆 | Volume Up |
| Swipe Down | 👇 | Volume Down |
| Circle | ⭕ | Screenshot |
| Pinch In | 🤏 | Toggle Mute |

---

## 📂 Project Structure

```
gesturedeck-ai/
├── app.py                         # FastAPI server + main loop
├── requirements.txt
├── config/
│   ├── gestures.json              # Gesture → Action mapping + settings
│   ├── settings.json              # App settings (camera, server, etc.)
│   └── profiles/                  # Profile presets
├── vision/
│   ├── hand_detector.py           # MediaPipe Hands wrapper
│   ├── face_detector.py           # Face expression detection
│   ├── landmark_processor.py      # Finger state detection
│   ├── gesture_classifier.py      # Rule-based static classifier
│   └── dynamic_gesture_tracker.py # Swipe, circle, pinch detection
├── engine/
│   ├── action_engine.py           # Gesture → Action dispatcher
│   ├── gesture_mapper.py          # Config loader + action catalog
│   ├── event_dispatcher.py        # Event bus (Observer pattern)
│   ├── combo_engine.py            # Gesture combo detection
│   ├── macro_sequence.py          # Multi-step action sequences
│   └── profile_manager.py         # Profile CRUD + switching
├── integrations/
│   ├── macro_controller.py        # PyAutoGUI macros
│   ├── obs_controller.py          # OBS WebSocket v5
│   ├── soundboard.py              # Pygame audio playback
│   └── system_controller.py       # Volume, media, brightness
├── frontend/
│   ├── templates/index.html       # Dashboard UI
│   └── static/
│       ├── css/style.css
│       ├── js/main.js
│       └── sounds/                # Sound effect files
└── utils/
    ├── logger.py
    ├── fps_counter.py
    └── helpers.py
```

---

## 📄 License

MIT
