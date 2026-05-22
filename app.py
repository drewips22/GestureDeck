"""
GestureDeck AI — Main Application v3
FastAPI server yang menjalankan:
  1. OpenCV + MediaPipe processing di background thread
  2. MJPEG video stream ke browser
  3. WebSocket untuk realtime gesture/log updates ke dashboard
  4. REST API untuk konfigurasi gesture, profiles, combos
  5. Face detection + Dynamic gesture tracking
"""

import asyncio
import json
import os
import sys
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import cv2
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.requests import Request

# Tambahkan root project ke path
sys.path.insert(0, os.path.dirname(__file__))

from vision.hand_detector import HandDetector
from vision.landmark_processor import LandmarkProcessor
from vision.gesture_classifier import GestureClassifier
from vision.face_detector import FaceDetector
from vision.dynamic_gesture_tracker import DynamicGestureTracker
from engine.gesture_mapper import GestureMapper
from engine.action_engine import ActionEngine
from engine.event_dispatcher import EventDispatcher
from engine.profile_manager import ProfileManager
from utils.fps_counter import FPSCounter
from utils.helpers import load_json

# ─── App Setup ───────────────────────────────────────────────────────────────

app = FastAPI(title="GestureDeck AI", version="3.0.0")

# Static files & templates
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")
app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(FRONTEND_DIR, "templates"))

# ─── Global State ────────────────────────────────────────────────────────────

class AppState:
    def __init__(self):
        self.current_gesture = "NONE"
        self.current_dynamic_gesture = "NONE"
        self.current_expression = "NONE"
        self.confidence = 0.0
        self.fps = 0.0
        self.is_running = False
        self.frame_bytes = None
        self.activity_logs = []
        self.connected_clients = set()
        self.lock = threading.Lock()
        self.finger_states = {}
        self.face_details = {}

state = AppState()

# ─── Load Config ─────────────────────────────────────────────────────────────

settings = load_json(os.path.join(os.path.dirname(__file__), "config", "settings.json"))

# ─── Initialize Modules ─────────────────────────────────────────────────────

event_dispatcher = EventDispatcher()
gesture_mapper = GestureMapper()
profile_manager = ProfileManager()

hand_detector = HandDetector(
    max_hands=gesture_mapper.get_setting("max_hands", 1),
    detection_confidence=0.7,
    tracking_confidence=0.6,
)
landmark_processor = LandmarkProcessor()
gesture_classifier = GestureClassifier(
    hold_frames=gesture_mapper.get_setting("gesture_hold_frames", 8),
    confidence_threshold=gesture_mapper.get_setting("confidence_threshold", 0.75),
)
face_detector = FaceDetector()
dynamic_tracker = DynamicGestureTracker()
action_engine = ActionEngine(gesture_mapper, event_dispatcher)
fps_counter = FPSCounter()

# ─── Action Event Handler ───────────────────────────────────────────────────

def on_action_executed(result):
    """Callback saat aksi berhasil dijalankan."""
    if result and result.get("success"):
        log_entry = {
            "time": datetime.fromtimestamp(result["timestamp"]).strftime("%H:%M:%S"),
            "gesture": result["gesture"],
            "action": result["description"],
        }
        with state.lock:
            state.activity_logs.insert(0, log_entry)
            state.activity_logs = state.activity_logs[:50]

event_dispatcher.subscribe("action_executed", on_action_executed)

# ─── Camera Processing Thread ───────────────────────────────────────────────

def camera_loop():
    """Background thread untuk capture kamera dan proses AI."""
    cam_config = settings.get("camera", {})
    cap = cv2.VideoCapture(cam_config.get("device_index", 0))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cam_config.get("width", 640))
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_config.get("height", 480))
    cap.set(cv2.CAP_PROP_FPS, cam_config.get("fps", 30))

    print("[Camera] Starting capture...")
    state.is_running = True

    while state.is_running:
        ret, frame = cap.read()
        if not ret:
            print("[Camera] Failed to read frame")
            time.sleep(0.1)
            continue

        frame = cv2.flip(frame, 1)

        # ── Hand AI Processing ──
        timestamp_ms = int(time.time() * 1000)
        results = hand_detector.detect(frame, timestamp_ms)
        hands = hand_detector.get_landmarks(results, frame.shape)

        gesture_data = {"gesture": "NONE", "confidence": 0.0, "confirmed": False}
        finger_states = {}
        dynamic_result = None

        if hands:
            landmarks = hands[0]
            finger_states = landmark_processor.get_finger_states(landmarks)
            gesture_data = gesture_classifier.classify(finger_states)

            # Static gesture action
            action_engine.process_gesture(gesture_data)

            # Dynamic gesture tracking
            if gesture_mapper.get_setting("dynamic_gestures_enabled", True):
                hand_center = landmark_processor.get_hand_center(landmarks)
                dynamic_result = dynamic_tracker.update(
                    hand_center, finger_states, landmarks
                )
                if dynamic_result:
                    action_engine.process_dynamic_gesture(dynamic_result)
        else:
            dynamic_tracker.update(None, {}, None)

        # ── Face Detection ──
        expression_data = {"expression": "NONE", "confidence": 0.0, "confirmed": False, "details": {}}
        if gesture_mapper.get_setting("face_detection_enabled", False):
            face_results = face_detector.detect(frame)
            expression_data = face_detector.get_expression(face_results, frame.shape)
            if expression_data.get("confirmed"):
                action_engine.process_face_expression(expression_data)

        # ── Draw Overlay ──
        frame = hand_detector.draw_landmarks(frame, results)

        gesture_name = gesture_data["gesture"]
        confidence = gesture_data["confidence"]

        # Dynamic gesture label
        dyn_label = ""
        if dynamic_result:
            dyn_label = f" | Dyn: {dynamic_result['gesture']}"

        # Expression label
        expr_label = ""
        if expression_data["expression"] != "NONE":
            expr_label = f" | Face: {expression_data['expression']}"

        color = (0, 255, 100) if gesture_name != "NONE" else (100, 100, 100)
        cv2.putText(
            frame, f"Gesture: {gesture_name}{dyn_label}{expr_label}", (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2,
        )
        cv2.putText(
            frame, f"Confidence: {confidence:.0%}", (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1,
        )

        # FPS
        fps_counter.tick()
        current_fps = fps_counter.get_fps()
        cv2.putText(
            frame, f"FPS: {current_fps}", (10, frame.shape[0] - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 1,
        )

        # Profile indicator
        active_profile = profile_manager.get_active_profile()
        cv2.putText(
            frame, f"Profile: {active_profile}", (frame.shape[1] - 200, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 255), 1,
        )

        # Encode ke JPEG
        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])

        with state.lock:
            state.frame_bytes = buffer.tobytes()
            state.current_gesture = gesture_name
            state.current_dynamic_gesture = dynamic_result["gesture"] if dynamic_result else "NONE"
            state.current_expression = expression_data["expression"]
            state.confidence = confidence
            state.fps = current_fps
            state.finger_states = finger_states
            state.face_details = expression_data.get("details", {})

    cap.release()
    hand_detector.release()
    face_detector.release()
    print("[Camera] Stopped")

# ─── Pydantic Models ─────────────────────────────────────────────────────────

class GestureUpdateRequest(BaseModel):
    action_type: str
    action: str
    params: Dict[str, Any] = {}
    description: str = ""
    cooldown_ms: int = 1500
    enabled: bool = True

class ProfileCreateRequest(BaseModel):
    name: str
    base_profile: Optional[str] = None

class ComboCreateRequest(BaseModel):
    name: str
    sequence: List[str]
    timeout_ms: int = 2000
    action_type: str = "macro"
    action: str = ""
    params: Dict[str, Any] = {}
    description: str = ""
    enabled: bool = True

class SettingsUpdateRequest(BaseModel):
    face_detection_enabled: Optional[bool] = None
    dynamic_gestures_enabled: Optional[bool] = None
    confidence_threshold: Optional[float] = None
    gesture_hold_frames: Optional[int] = None

# ─── FastAPI Routes ──────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    """Start camera thread saat server dimulai."""
    thread = threading.Thread(target=camera_loop, daemon=True)
    thread.start()
    print("[Server] GestureDeck AI v3.0 started on http://localhost:8000")


@app.on_event("shutdown")
async def shutdown():
    """Stop camera thread saat server dihentikan."""
    state.is_running = False
    action_engine.soundboard.cleanup()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Halaman utama dashboard."""
    return templates.TemplateResponse(request=request, name="index.html")

def generate_frames():
    """Generator untuk MJPEG streaming."""
    while True:
        with state.lock:
            frame = state.frame_bytes
        if frame:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
            )
        time.sleep(0.03)


@app.get("/video_feed")
async def video_feed():
    """Endpoint video streaming MJPEG."""
    return StreamingResponse(
        generate_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint untuk realtime updates."""
    await websocket.accept()
    state.connected_clients.add(websocket)

    try:
        while True:
            with state.lock:
                data = {
                    "type": "status",
                    "gesture": state.current_gesture,
                    "dynamic_gesture": state.current_dynamic_gesture,
                    "expression": state.current_expression,
                    "confirmed_gesture": gesture_classifier.get_confirmed_gesture(),
                    "confidence": state.confidence,
                    "fps": state.fps,
                    "finger_states": state.finger_states,
                    "face_details": state.face_details,
                    "logs": state.activity_logs[:10],
                    "is_running": state.is_running,
                    "active_profile": profile_manager.get_active_profile(),
                    "face_detection_enabled": gesture_mapper.get_setting(
                        "face_detection_enabled", False
                    ),
                    "dynamic_gestures_enabled": gesture_mapper.get_setting(
                        "dynamic_gestures_enabled", True
                    ),
                }
            await websocket.send_json(data)
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        state.connected_clients.discard(websocket)
    except Exception:
        state.connected_clients.discard(websocket)

# ─── Gesture Config API ──────────────────────────────────────────────────────

@app.get("/api/gestures")
async def get_gestures():
    """Daftar semua gesture."""
    return gesture_mapper.get_all_gestures()


@app.get("/api/action-types")
async def get_action_types():
    """Katalog action types."""
    return gesture_mapper.get_action_catalog()


@app.put("/api/gestures/{gesture_name}")
async def update_gesture(gesture_name: str, body: GestureUpdateRequest):
    """Update konfigurasi gesture."""
    gestures = gesture_mapper.get_all_gestures()
    if gesture_name not in gestures:
        raise HTTPException(status_code=404, detail=f"Gesture '{gesture_name}' not found")

    data = body.model_dump()
    success = gesture_mapper.update_gesture(gesture_name, data)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to update gesture")

    gesture_mapper.save_config()
    return {
        "success": True,
        "gesture": gesture_name,
        "saved": True,
        "config": gesture_mapper.get_all_gestures().get(gesture_name),
    }


@app.post("/api/gestures/{gesture_name}/toggle")
async def toggle_gesture(gesture_name: str):
    """Toggle enabled/disabled."""
    new_state = gesture_mapper.toggle_gesture(gesture_name)
    if new_state is None:
        raise HTTPException(status_code=404, detail=f"Gesture '{gesture_name}' not found")

    gesture_mapper.save_config()
    return {"success": True, "gesture": gesture_name, "enabled": new_state, "saved": True}


@app.get("/api/status")
async def get_status():
    """Status sistem."""
    with state.lock:
        return {
            "gesture": state.current_gesture,
            "dynamic_gesture": state.current_dynamic_gesture,
            "expression": state.current_expression,
            "confidence": state.confidence,
            "fps": state.fps,
            "is_running": state.is_running,
            "active_profile": profile_manager.get_active_profile(),
        }

# ─── Profile API ─────────────────────────────────────────────────────────────

@app.get("/api/profiles")
async def get_profiles():
    """Daftar semua profile."""
    return {
        "profiles": profile_manager.get_profiles(),
        "active": profile_manager.get_active_profile(),
    }


@app.post("/api/profiles")
async def create_profile(body: ProfileCreateRequest):
    """Buat profile baru."""
    success = profile_manager.create_profile(body.name, body.base_profile)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to create profile")
    return {"success": True, "name": body.name}


@app.post("/api/profiles/{profile_name}/activate")
async def activate_profile(profile_name: str):
    """Switch ke profile tertentu."""
    config = profile_manager.switch_profile(profile_name)
    if config is None:
        raise HTTPException(status_code=404, detail=f"Profile '{profile_name}' not found")

    # Reload gesture mapper
    gesture_mapper.reload()
    # Update combo engine
    combos = gesture_mapper.get_setting("combos", [])
    action_engine.combo_engine.set_combos(combos)

    return {"success": True, "profile": profile_name}


@app.delete("/api/profiles/{profile_name}")
async def delete_profile(profile_name: str):
    """Hapus profile."""
    success = profile_manager.delete_profile(profile_name)
    if not success:
        raise HTTPException(status_code=400, detail="Cannot delete profile")
    return {"success": True}


@app.post("/api/profiles/save-as/{profile_name}")
async def save_as_profile(profile_name: str):
    """Simpan konfigurasi saat ini sebagai profile."""
    success = profile_manager.save_current_as(profile_name)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to save profile")
    return {"success": True, "name": profile_name}

# ─── Combo API ───────────────────────────────────────────────────────────────

@app.get("/api/combos")
async def get_combos():
    """Daftar semua combos."""
    return {"combos": action_engine.combo_engine.get_all_combos()}


@app.post("/api/combos")
async def create_combo(body: ComboCreateRequest):
    """Tambah combo baru."""
    combo = body.model_dump()
    action_engine.combo_engine.add_combo(combo)
    # Simpan ke config
    all_combos = action_engine.combo_engine.get_all_combos()
    gesture_mapper.settings["combos"] = all_combos
    gesture_mapper.save_config()
    return {"success": True, "combo": combo}


@app.delete("/api/combos/{combo_name}")
async def delete_combo(combo_name: str):
    """Hapus combo."""
    action_engine.combo_engine.remove_combo(combo_name)
    all_combos = action_engine.combo_engine.get_all_combos()
    gesture_mapper.settings["combos"] = all_combos
    gesture_mapper.save_config()
    return {"success": True}


# ─── Settings API ────────────────────────────────────────────────────────────

@app.get("/api/settings")
async def get_settings():
    """Mendapatkan pengaturan aplikasi."""
    return {
        "face_detection_enabled": gesture_mapper.get_setting("face_detection_enabled", False),
        "dynamic_gestures_enabled": gesture_mapper.get_setting("dynamic_gestures_enabled", True),
        "confidence_threshold": gesture_mapper.get_setting("confidence_threshold", 0.75),
        "gesture_hold_frames": gesture_mapper.get_setting("gesture_hold_frames", 8),
        "active_profile": profile_manager.get_active_profile(),
    }


@app.put("/api/settings")
async def update_settings(body: SettingsUpdateRequest):
    """Update pengaturan aplikasi."""
    updates = body.model_dump(exclude_none=True)
    for key, value in updates.items():
        gesture_mapper.settings[key] = value
    gesture_mapper.save_config()
    return {"success": True, "settings": updates}


# ─── Soundboard API ──────────────────────────────────────────────────────────

@app.get("/api/sounds")
async def get_sounds():
    """Daftar file audio yang tersedia."""
    return {"sounds": action_engine.soundboard.get_available_sounds()}


# ─── Run Server ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    server_config = settings.get("server", {})
    uvicorn.run(
        "app:app",
        host=server_config.get("host", "0.0.0.0"),
        port=server_config.get("port", 8000),
        reload=False,
    )
